import 'fake-indexeddb/auto'
import Dexie from 'dexie'
import { completedMetadata } from './baseline-fixture.mjs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { createKernelDatabase } from '../../.tmp-kernel/src/access-kernel/database.js'
import { AccessKernel } from '../../.tmp-kernel/src/access-kernel/kernel.js'
import { principalKey } from '../../.tmp-kernel/src/access-kernel/context.js'

const NOW = Date.parse('2026-10-14T10:00:00.000Z')
function context(userId = 'A', overrides = {}) {
  return {
    protocol: 1,
    principal: { apiRealm: 'https://workshop.example/api/v1', organizationId: 'org', userId },
    accountLocationId: 'loc',
    selectedLocationId: 'loc',
    capabilities: ['customers.read', 'customers.write', 'sync.push'],
    authorizationEpoch: `${userId}-epoch`.padEnd(43, '_'),
    policyRevision: 'ocwp-access-baseline-2',
    datasetIncarnation: '0199ba00-0000-7000-8000-000000000001',
    verifiedAt: new Date(NOW).toISOString(),
    offlineUntil: new Date(NOW + 3_600_000).toISOString(),
    snapshotProtocol: 'baseline-v1',
    ...overrides,
  }
}
function command(id = 'operation-A', entityId = 'customer-shared') {
  return {
    envelope: {
      mutation_id: id,
      entity_type: 'customer',
      entity_id: entityId,
      operation: 'create',
      organization_id: 'org',
      location_id: 'loc',
      base_version: null,
      occurred_at: new Date(NOW).toISOString(),
      payload: { display_name: 'Private A', unknown: { retained: true } },
    },
    optimistic: {
      customer_id: entityId,
      organization_id: 'org',
      location_id: 'loc',
      version: 1,
      display_name: 'Private A',
    },
    dependsOn: [],
    localEvents: [{ action: 'local-evidence', detail: { retained: true } }],
  }
}
async function setup(t) {
  const db = createKernelDatabase(`kernel-test-${crypto.randomUUID()}`)
  let now = NOW
  const kernel = new AccessKernel(db, { now: () => now, newId: () => crypto.randomUUID() })
  t.after(async () => {
    db.close()
    await db.delete()
  })
  await db.open()
  return {
    db,
    kernel,
    setNow(value) {
      now = value
    },
  }
}
async function verified(kernel, value = context()) {
  const attempt = await kernel.beginVerification(crypto.randomUUID())
  return kernel.acceptVerifiedContext(attempt, value)
}
// Synthetic supported-protocol completion proof for kernel unit tests only.
// Actual supported-server negotiation is qualified separately.
async function completedBaseline(db, kernel, value = context()) {
  const initial = await verified(kernel, value)
  await db.cachePartitions.update(initial.ticket.partitionId, {
    baselineComplete: true,
    status: 'active',
    cursor: 'opaque-fixture-checkpoint',
    baseline: completedMetadata(initial.ticket, value, 'opaque-fixture-checkpoint'),
  })
  const accepted = await verified(kernel, value)
  assert.equal(accepted.state, 'READY')
  return accepted.ticket
}

test('fresh verified context is blocked; no legacy data or queue is adopted', async (t) => {
  const { db, kernel } = await setup(t)
  await db.mutationQueue.put({
    ...command().envelope,
    state: 'pending',
    queued_at: 'legacy',
    unknown_author: 'A',
  })
  await db.customers.put(command().optimistic)
  const result = await verified(kernel)
  assert.equal(result.state, 'BASELINE_REQUIRED')
  await assert.rejects(
    kernel.readEntity(result.ticket, 'customer', 'customer-shared'),
    /baseline|ready/i,
  )
  await assert.rejects(kernel.listDispatchable(result.ticket, 10), /baseline|ready/i)
  assert.equal(await db.operationJournal.count(), 0)
  assert.equal(await db.mutationQueue.count(), 1)
})

test('a context verified later than the kernel clock is refused with the typed clock error', async (t) => {
  const { db, kernel, setNow } = await setup(t)
  setNow(NOW - 1)
  await assert.rejects(verified(kernel), (error) => {
    assert.equal(error.name, 'ServerContextClockError')
    assert.equal(error.message, 'Server context lease does not match the device clock')
    return true
  })
  assert.equal(await db.accessContexts.count(), 0)
  assert.equal(await db.cachePartitions.count(), 0)
})

test('a lease already over on the kernel clock is refused with the typed clock error', async (t) => {
  const { db, kernel, setNow } = await setup(t)
  // The default lease ends exactly one hour after its verification time.
  setNow(NOW + 3_600_000)
  await assert.rejects(verified(kernel), (error) => {
    assert.equal(error.name, 'ServerContextClockError')
    assert.equal(error.message, 'Server context lease does not match the device clock')
    return true
  })
  assert.equal(await db.accessContexts.count(), 0)
  assert.equal(await db.cachePartitions.count(), 0)
})

test('same-scope A/B queues, overlays, conflicts and local evidence stay separate', async (t) => {
  const { db, kernel } = await setup(t)
  const a = await completedBaseline(db, kernel)
  const original = command()
  await kernel.commitLocalCommand(a, original)
  original.envelope.payload.display_name = 'caller mutation'
  assert.equal(
    (await kernel.readEntity(a, 'customer', 'customer-shared')).optimistic.display_name,
    'Private A',
  )
  const b = await completedBaseline(db, kernel, context('B'))
  assert.equal(await kernel.readEntity(b, 'customer', 'customer-shared'), undefined)
  assert.deepEqual((await kernel.listDispatchable(b, 10)).operations, [])
  assert.deepEqual(await kernel.readOperation(b, 'operation-A'), undefined)
  assert.equal(
    (await db.operationJournal.get('operation-A')).envelope.payload.display_name,
    'Private A',
  )
  await assert.rejects(kernel.commitLocalCommand(a, command('late-A')), /fenced|session/i)
  assert.equal(await db.operationJournal.get('late-A'), undefined)
})

test('lost ACK and fenced old results retain the original ID and full envelope', async (t) => {
  const { db, kernel } = await setup(t)
  let a = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(a, command())
  const first = await kernel.listDispatchable(a, 10)
  assert.equal(first.operations.length, 1)
  const before = await db.operationJournal.get('operation-A')
  const accepted = await verified(kernel)
  a = accepted.ticket
  await assert.rejects(
    kernel.applyPushResult(first.ticket, first, {
      results: [
        {
          mutation_id: 'operation-A',
          entity_id: 'customer-shared',
          status: 'applied',
          entity_version: 1,
        },
      ],
    }),
    /fenced|session/i,
  )
  const second = await kernel.listDispatchable(a, 10)
  assert.deepEqual(second.operations[0].envelope, first.operations[0].envelope)
  await kernel.applyPushResult(a, second, {
    results: [
      {
        mutation_id: 'operation-A',
        entity_id: 'customer-shared',
        status: 'applied',
        entity_version: 1,
      },
    ],
  })
  assert.equal((await db.operationDelivery.get('operation-A')).state, 'applied')
  assert.deepEqual(await db.operationJournal.get('operation-A'), before)
})

test('conflicts retain immutable full journal and events across reopen; independent work progresses', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(ticket, command())
  const child = command('dependent', 'other-customer')
  child.dependsOn = ['operation-A']
  await kernel.commitLocalCommand(ticket, child)
  await kernel.commitLocalCommand(ticket, command('independent', 'third-customer'))
  const batch = await kernel.listDispatchable(ticket, 10)
  assert.deepEqual(
    batch.operations.map((row) => row.mutationId),
    ['operation-A', 'independent'],
  )
  await kernel.applyPushResult(ticket, batch, {
    results: batch.operations.map((row) =>
      row.mutationId === 'operation-A'
        ? {
            mutation_id: row.mutationId,
            entity_id: row.entityId,
            status: 'conflict',
            entity_version: null,
            error_code: 'sync_conflict',
            error_message: 'stale base',
          }
        : {
            mutation_id: row.mutationId,
            entity_id: row.entityId,
            status: 'applied',
            entity_version: 1,
          },
    ),
  })
  await kernel.listDispatchable(ticket, 10)
  assert.equal((await db.operationDelivery.get('dependent')).state, 'held_dependency')
  const evidence = await kernel.readOperation(ticket, 'operation-A')
  assert.deepEqual(evidence.operation.envelope, command().envelope)
  assert.equal(evidence.delivery.state, 'rejected')
  assert.ok(evidence.events.some((row) => row.kind === 'local'))
  assert.ok(evidence.events.some((row) => row.kind === 'result'))
  db.close()
  await db.open()
  assert.deepEqual(await kernel.readOperation(ticket, 'operation-A'), evidence)
})

for (const [name, mutate] of [
  [
    'wrong entity',
    (rows) => {
      rows[0].entity_id = 'foreign'
    },
  ],
  [
    'unrequested ID',
    (rows) => {
      rows[0].mutation_id = 'unknown'
    },
  ],
  [
    'duplicate results',
    (rows) => {
      rows.push({ ...rows[0] })
    },
  ],
  [
    'invalid version',
    (rows) => {
      rows[0].entity_version = 0
    },
  ],
  [
    'fractional version',
    (rows) => {
      rows[0].entity_version = 1.5
    },
  ],
  [
    'invalid status',
    (rows) => {
      rows[0].status = 'ignored'
    },
  ],
  [
    'missing result',
    (rows) => {
      rows.pop()
    },
  ],
])
  test(`corrupt ACK (${name}) acknowledges nothing and holds the attempt`, async (t) => {
    const { db, kernel } = await setup(t)
    const ticket = await completedBaseline(db, kernel)
    await kernel.commitLocalCommand(ticket, command())
    await kernel.commitLocalCommand(ticket, command('independent', 'other'))
    const batch = await kernel.listDispatchable(ticket, 10)
    const rows = batch.operations.map((op) => ({
      mutation_id: op.mutationId,
      entity_id: op.entityId,
      status: 'applied',
      entity_version: 1,
    }))
    mutate(rows)
    await assert.rejects(
      kernel.applyPushResult(ticket, batch, { results: rows }),
      /invalid|mismatch/i,
    )
    assert.deepEqual(
      (await db.operationDelivery.toArray()).map((row) => row.state),
      ['held_integrity', 'held_integrity'],
    )
    assert.equal(await db.operationJournal.count(), 2)
  })

test('read-only/write-only/grant changes and unknown entities deny by default', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(
    db,
    kernel,
    context('A', { capabilities: ['customers.write', 'sync.push'] }),
  )
  await kernel.commitLocalCommand(ticket, command())
  await assert.rejects(kernel.readEntity(ticket, 'customer', 'customer-shared'), /capability/i)
  await assert.rejects(kernel.readOperation(ticket, 'operation-A'), /capability/i)
  await assert.rejects(
    kernel.readEntity(ticket, 'unknown', 'customer-shared'),
    /entity|capability/i,
  )
  const changed = await verified(
    kernel,
    context('A', { authorizationEpoch: 'revoked'.padEnd(43, '_'), capabilities: ['sync.push'] }),
  )
  assert.equal(changed.state, 'BASELINE_REQUIRED')
  await assert.rejects(kernel.listDispatchable(changed.ticket, 10), /baseline|ready/i)
  assert.equal(
    (await db.operationJournal.get('operation-A')).principalKey,
    principalKey(context().principal),
  )
})

test('offline continuation expires, rejects clock rollback and cannot resume from stored ticket on reload', async (t) => {
  const { db, kernel, setNow } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  await kernel.continueOffline(ticket)
  await kernel.commitLocalCommand(ticket, command())
  await assert.rejects(kernel.listDispatchable(ticket, 10), /online|ready/i)
  const reloaded = new AccessKernel(db, { now: () => NOW, newId: () => crypto.randomUUID() })
  await assert.rejects(reloaded.readEntity(ticket, 'customer', 'customer-shared'), /session/i)
  setNow(NOW - 1)
  await assert.rejects(kernel.readEntity(ticket, 'customer', 'customer-shared'), /clock|expired/i)
  setNow(NOW + 3_600_000)
  await assert.rejects(kernel.commitLocalCommand(ticket, command('expired')), /clock|expired/i)
})

test('stale logout cannot lock a newer principal in another tab', async (t) => {
  const { db, kernel } = await setup(t)
  const a = await completedBaseline(db, kernel)
  const secondTab = new AccessKernel(db, { now: () => NOW, newId: () => crypto.randomUUID() })
  const b = await completedBaseline(db, secondTab, context('B'))
  await assert.rejects(kernel.lockContext(a), /fenced|session/i)
  await secondTab.commitLocalCommand(b, command('B'))
  assert.equal(
    (await db.operationJournal.get('B')).principalKey,
    principalKey(context('B').principal),
  )
})

test('delayed command queued behind a winning identity switch cannot partially commit', async (t) => {
  const { db, kernel } = await setup(t)
  const a = await completedBaseline(db, kernel)
  // IDB readwrite transactions serialize on shared deviceControl, not a pre-await React check.
  const barrier = db.transaction('rw', db.deviceControl, async () => {
    const device = await db.deviceControl.get('device')
    await db.deviceControl.put({
      ...device,
      generation: device.generation + 1,
      state: 'VERIFYING',
      tabAttemptId: 'other-tab',
    })
  })
  const delayed = kernel.commitLocalCommand(a, command('delayed'))
  await barrier
  await assert.rejects(delayed, /fenced/i)
  assert.equal(await db.operationJournal.count(), 0)
  assert.equal(await db.operationDelivery.count(), 0)
  assert.equal(await db.operationEvents.count(), 0)
})

test('commit and conflict recording roll back atomically on storage failure', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  const failEvent = () => {
    throw new DOMException('simulated quota', 'QuotaExceededError')
  }
  db.operationEvents.hook('creating', failEvent)
  await assert.rejects(kernel.commitLocalCommand(ticket, command()), /quota/)
  assert.equal(await db.operationJournal.count(), 0)
  assert.equal(await db.operationDelivery.count(), 0)
  assert.equal((await db.deviceControl.get('device')).localSequence, 0)
  db.operationEvents.hook('creating').unsubscribe(failEvent)
  await kernel.commitLocalCommand(ticket, command())
  const batch = await kernel.listDispatchable(ticket, 10)
  db.operationEvents.hook('creating', failEvent)
  await assert.rejects(
    kernel.applyPushResult(ticket, batch, {
      results: [
        {
          mutation_id: 'operation-A',
          entity_id: 'customer-shared',
          status: 'conflict',
          entity_version: null,
          error_code: 'sync_conflict',
          error_message: 'kept',
        },
      ],
    }),
    /quota/,
  )
  assert.equal((await db.operationDelivery.get('operation-A')).state, 'inflight')
  assert.equal(
    (await db.operationJournal.get('operation-A')).envelope.payload.display_name,
    'Private A',
  )
  db.operationEvents.hook('creating').unsubscribe(failEvent)
})

test('journal and local evidence reject updates/deletion through the database adapter', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(ticket, command())
  await assert.rejects(
    db.operationJournal.update('operation-A', { envelope: command('different').envelope }),
    /immutable/i,
  )
  await assert.rejects(db.operationJournal.delete('operation-A'), /immutable/i)
  const event = (await db.operationEvents.toArray())[0]
  await assert.rejects(db.operationEvents.update(event.sequence, { details: {} }), /immutable/i)
  await assert.rejects(db.operationEvents.delete(event.sequence), /immutable/i)
})

test('two dispatchers cannot claim the same generation concurrently', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(ticket, command())
  const results = await Promise.allSettled([
    kernel.listDispatchable(ticket, 10),
    kernel.listDispatchable(ticket, 10),
  ])
  assert.equal(results.filter((result) => result.status === 'fulfilled').length, 1)
  assert.equal(results.filter((result) => result.status === 'rejected').length, 1)
  assert.equal((await db.operationDelivery.get('operation-A')).attempts, 1)
})

test('same-epoch lease renewal keeps the partition/cursor; changed grants never reuse it', async (t) => {
  const { db, kernel } = await setup(t)
  const original = await completedBaseline(db, kernel)
  const renewed = await verified(
    kernel,
    context('A', { offlineUntil: new Date(NOW + 7_200_000).toISOString() }),
  )
  assert.equal(renewed.ticket.partitionId, original.partitionId)
  assert.equal(
    (await db.cachePartitions.get(original.partitionId)).cursor,
    'opaque-fixture-checkpoint',
  )
  const changed = await verified(kernel, context('A', { capabilities: ['customers.read'] }))
  assert.equal(changed.state, 'BASELINE_REQUIRED')
  assert.notEqual(changed.ticket.partitionId, original.partitionId)
  assert.equal((await db.cachePartitions.get(changed.ticket.partitionId)).cursor, null)
  const oldAgain = await verified(kernel, context())
  assert.equal(oldAgain.state, 'BASELINE_REQUIRED')
  assert.notEqual(oldAgain.ticket.partitionId, original.partitionId)
})

test('author realm and workshop switches cannot retarget unchanged pending operations', async (t) => {
  const { db, kernel } = await setup(t)
  const original = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(original, command())
  for (const value of [
    context('A', {
      principal: { ...context().principal, apiRealm: 'https://other.example/api/v1' },
    }),
    context('A', { accountLocationId: 'other', selectedLocationId: 'other' }),
  ]) {
    const switched = await completedBaseline(db, kernel, value)
    assert.deepEqual((await kernel.listDispatchable(switched, 10)).operations, [])
    assert.equal(await kernel.readOperation(switched, 'operation-A'), undefined)
  }
  assert.deepEqual((await db.operationJournal.get('operation-A')).envelope, command().envelope)
})

test('held earlier work blocks the same aggregate without blocking independent aggregates', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(ticket, command())
  await kernel.commitLocalCommand(ticket, command('same-aggregate'))
  await kernel.commitLocalCommand(ticket, command('independent', 'other'))
  await db.operationDelivery.update('operation-A', { state: 'held_integrity' })
  const batch = await kernel.listDispatchable(ticket, 10)
  assert.deepEqual(
    batch.operations.map((operation) => operation.mutationId),
    ['independent'],
  )
  assert.equal((await db.operationDelivery.get('same-aggregate')).state, 'held_dependency')
})

test('same-ID retry cannot silently replace local event evidence', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(ticket, command())
  await kernel.commitLocalCommand(ticket, command())
  const changed = command()
  changed.localEvents = [{ action: 'replaced' }]
  await assert.rejects(kernel.commitLocalCommand(ticket, changed), /collision|immutable/i)
  assert.equal(await db.operationEvents.count(), 1)
})

for (const reason of ['unauthorized', 'forbidden'])
  test(`${reason} holds work and stops dispatch without false acknowledgement`, async (t) => {
    const { db, kernel } = await setup(t)
    const ticket = await completedBaseline(db, kernel)
    await kernel.commitLocalCommand(ticket, command())
    const batch = await kernel.listDispatchable(ticket, 10)
    await kernel.deferDispatch(ticket, batch, reason)
    assert.equal((await db.operationDelivery.get('operation-A')).state, 'held_authorization')
    assert.equal((await db.operationDelivery.get('operation-A')).result, null)
    await assert.rejects(kernel.listDispatchable(ticket, 10), /ready/i)
    assert.deepEqual((await db.operationJournal.get('operation-A')).envelope, command().envelope)
  })

test('transient retry obeys backoff and reuses the exact envelope/ID', async (t) => {
  const { db, kernel, setNow } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(ticket, command())
  const first = await kernel.listDispatchable(ticket, 10)
  await kernel.deferDispatch(ticket, first, 'transient')
  assert.deepEqual((await kernel.listDispatchable(ticket, 10)).operations, [])
  setNow(NOW + 2000)
  const retry = await kernel.listDispatchable(ticket, 10)
  assert.deepEqual(retry.operations, first.operations)
  assert.equal((await db.operationDelivery.get('operation-A')).attempts, 2)
})

test('in-flight repository arguments are captured before the first asynchronous boundary', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  const suppliedTicket = structuredClone(ticket)
  const pending = kernel.commitLocalCommand(suppliedTicket, command())
  suppliedTicket.principalKey = 'foreign-after-call'
  await pending
  assert.equal((await db.operationJournal.get('operation-A')).principalKey, ticket.principalKey)
})

test('confirmed projections are partitioned and their payload scope/version is validated', async (t) => {
  const { db, kernel } = await setup(t)
  const a = await completedBaseline(db, kernel)
  const payload = command().optimistic
  await db.cacheRecords.add({
    partitionId: a.partitionId,
    entityType: 'customer',
    entityId: 'customer-shared',
    version: 1,
    payload,
  })
  assert.deepEqual((await kernel.readEntity(a, 'customer', 'customer-shared')).confirmed, payload)
  await db.cacheRecords.update([a.partitionId, 'customer', 'customer-shared'], { version: 2 })
  await assert.rejects(kernel.readEntity(a, 'customer', 'customer-shared'), /version|integrity/i)
  await db.cacheRecords.update([a.partitionId, 'customer', 'customer-shared'], {
    version: 1,
    payload: { ...payload, location_id: 'foreign' },
  })
  await assert.rejects(kernel.readEntity(a, 'customer', 'customer-shared'), /scope/i)
  const b = await completedBaseline(db, kernel, context('B'))
  assert.equal(await kernel.readEntity(b, 'customer', 'customer-shared'), undefined)
})

test('applied ACK preserves an explicitly unconfirmed projection until server-version coverage', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(ticket, command())
  const batch = await kernel.listDispatchable(ticket, 10)
  await kernel.applyPushResult(ticket, batch, {
    results: [
      {
        mutation_id: 'operation-A',
        entity_id: 'customer-shared',
        status: 'applied',
        entity_version: 1,
      },
    ],
  })
  const awaiting = await kernel.readEntity(ticket, 'customer', 'customer-shared')
  assert.equal(awaiting.optimistic.display_name, 'Private A')
  assert.equal(awaiting.confirmed, undefined)
  assert.equal(awaiting.optimisticStatus, 'applied_awaiting_projection')
  db.close()
  await db.open()
  assert.deepEqual(await kernel.readEntity(ticket, 'customer', 'customer-shared'), awaiting)
  const confirmed = { ...command().optimistic, display_name: 'Server normalized value' }
  await db.cacheRecords.add({
    partitionId: ticket.partitionId,
    entityType: 'customer',
    entityId: 'customer-shared',
    version: 1,
    payload: confirmed,
  })
  const covered = await kernel.readEntity(ticket, 'customer', 'customer-shared')
  assert.deepEqual(covered.confirmed, confirmed)
  assert.equal(covered.optimistic, undefined)
  assert.equal(covered.optimisticStatus, undefined)
  assert.equal(await db.operationJournal.count(), 1)
})

test('same-author pending work after a new completed epoch is visible exactly when replay-eligible', async (t) => {
  const { db, kernel } = await setup(t)
  const first = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(first, command())
  const next = await completedBaseline(
    db,
    kernel,
    context('A', { authorizationEpoch: 'A-next'.padEnd(43, '_') }),
  )
  const visible = await kernel.readEntity(next, 'customer', 'customer-shared')
  assert.equal(visible.optimistic.display_name, 'Private A')
  assert.equal(visible.optimisticStatus, 'pending')
  const batch = await kernel.listDispatchable(next, 10)
  assert.deepEqual(batch.operations[0].envelope, command().envelope)
  assert.equal(batch.operations[0].authoredUnderEpoch, 'A-epoch'.padEnd(43, '_'))
  const revoked = await completedBaseline(
    db,
    kernel,
    context('A', {
      authorizationEpoch: 'A-revoked'.padEnd(43, '_'),
      capabilities: ['customers.read', 'sync.push'],
    }),
  )
  assert.equal(await kernel.readEntity(revoked, 'customer', 'customer-shared'), undefined)
  assert.deepEqual((await kernel.listDispatchable(revoked, 10)).operations, [])
  assert.equal((await db.operationDelivery.get('operation-A')).state, 'held_authorization')
})

test('rejected parent suppresses its dependent overlay before a new dispatch attempt', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(ticket, command())
  const child = command('child', 'child-entity')
  child.dependsOn = ['operation-A']
  await kernel.commitLocalCommand(ticket, child)
  const batch = await kernel.listDispatchable(ticket, 10)
  await kernel.applyPushResult(ticket, batch, {
    results: [
      {
        mutation_id: 'operation-A',
        entity_id: 'customer-shared',
        status: 'conflict',
        entity_version: null,
        error_code: 'sync_conflict',
        error_message: 'stale',
      },
    ],
  })
  assert.equal(await kernel.readEntity(ticket, 'customer', 'child-entity'), undefined)
  assert.equal(await db.operationJournal.count(), 2)
})

test('dispatcher work is bounded independently of retained applied journal history', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(ticket, command('sample'))
  const sample = await db.operationJournal.get('sample')
  const metadata = await db.operationDelivery.get('sample')
  await db.operationDelivery.update('sample', { state: 'applied', dispatchable: 0, unresolved: 0 })
  const journals = [],
    deliveries = []
  for (let index = 0; index < 1001; index++) {
    const id = `historical-${index}`
    journals.push({ ...sample, mutationId: id, localSequence: index + 2 })
    deliveries.push({
      ...metadata,
      mutationId: id,
      localSequence: index + 2,
      state: 'applied',
      dispatchable: 0,
      unresolved: 0,
    })
  }
  await db.operationJournal.bulkAdd(journals)
  await db.operationDelivery.bulkAdd(deliveries)
  await db.deviceControl.update('device', { localSequence: 1002 })
  let journalReads = 0,
    deliveryReads = 0
  db.operationJournal.hook('reading', (row) => {
    journalReads++
    return row
  })
  db.operationDelivery.hook('reading', (row) => {
    deliveryReads++
    return row
  })
  assert.deepEqual((await kernel.listDispatchable(ticket, 1)).operations, [])
  assert.equal(journalReads, 0)
  assert.equal(deliveryReads, 0)
})

test('bounded dispatch scan makes progress past backoff without changing per-aggregate order', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  for (let index = 0; index < 105; index++) {
    const id = `backoff-${index}`
    await kernel.commitLocalCommand(ticket, command(id, id))
    await db.operationDelivery.update(id, { retryAt: NOW + 10_000 })
  }
  await kernel.commitLocalCommand(ticket, command('independent-ready', 'ready'))
  let metadataReads = 0
  db.operationDelivery.hook('reading', (row) => {
    metadataReads++
    return row
  })
  assert.deepEqual((await kernel.listDispatchable(ticket, 1)).operations, [])
  assert.ok(metadataReads <= 100)
  const renewed = await verified(kernel)
  const next = await kernel.listDispatchable(renewed.ticket, 1)
  assert.deepEqual(
    next.operations.map((row) => row.mutationId),
    ['independent-ready'],
  )
})

test('projection reads do not load immutable history already covered by the confirmed version', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(ticket, command())
  const batch = await kernel.listDispatchable(ticket, 10)
  await kernel.applyPushResult(ticket, batch, {
    results: [
      {
        mutation_id: 'operation-A',
        entity_id: 'customer-shared',
        status: 'applied',
        entity_version: 1,
      },
    ],
  })
  await db.cacheRecords.add({
    partitionId: ticket.partitionId,
    entityType: 'customer',
    entityId: 'customer-shared',
    version: 1,
    payload: command().optimistic,
  })
  let journalReads = 0
  db.operationJournal.hook('reading', (row) => {
    journalReads++
    return row
  })
  const view = await kernel.readEntity(ticket, 'customer', 'customer-shared')
  assert.equal(view.optimistic, undefined)
  assert.equal(journalReads, 0)
})

test('dispatch scan wraps back to deferred earlier work after backoff elapses', async (t) => {
  const { db, kernel, setNow } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(ticket, command('earlier', 'earlier-entity'))
  await db.operationDelivery.update('earlier', { retryAt: NOW + 2000 })
  await kernel.commitLocalCommand(ticket, command('ready', 'later-entity'))
  const later = await kernel.listDispatchable(ticket, 1)
  assert.deepEqual(
    later.operations.map((row) => row.mutationId),
    ['ready'],
  )
  await kernel.applyPushResult(ticket, later, {
    results: [
      { mutation_id: 'ready', entity_id: 'later-entity', status: 'applied', entity_version: 1 },
    ],
  })
  setNow(NOW + 2000)
  const earlier = await kernel.listDispatchable(ticket, 1)
  assert.deepEqual(
    earlier.operations.map((row) => row.mutationId),
    ['earlier'],
  )
})

test('optimistic version must describe the same original command version', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  const invalid = command()
  invalid.optimistic.version = 999
  await assert.rejects(kernel.commitLocalCommand(ticket, invalid), /version/i)
  assert.equal(await db.operationJournal.count(), 0)
})

test('implicit aggregate predecessors also gate transitive dependent projections', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(ticket, command('p1', 'parent'))
  const p2 = command('p2', 'parent')
  p2.envelope.operation = 'update'
  p2.envelope.base_version = 1
  p2.optimistic.version = 2
  await kernel.commitLocalCommand(ticket, p2)
  const child = command('child', 'child')
  child.dependsOn = ['p2']
  await kernel.commitLocalCommand(ticket, child)
  const batch = await kernel.listDispatchable(ticket, 10)
  assert.deepEqual(
    batch.operations.map((row) => row.mutationId),
    ['p1'],
  )
  await kernel.applyPushResult(ticket, batch, {
    results: [
      {
        mutation_id: 'p1',
        entity_id: 'parent',
        status: 'conflict',
        entity_version: null,
        error_code: 'sync_conflict',
        error_message: 'stale parent',
      },
    ],
  })
  assert.equal(await kernel.readEntity(ticket, 'customer', 'parent'), undefined)
  assert.equal(await kernel.readEntity(ticket, 'customer', 'child'), undefined)
  assert.equal(await db.operationJournal.count(), 3)
})

test('projection candidate pages stay bounded and retain older eligible fallback', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(ticket, command('rejected-parent', 'separate-parent'))
  const batch = await kernel.listDispatchable(ticket, 1)
  await kernel.applyPushResult(ticket, batch, {
    results: [
      {
        mutation_id: 'rejected-parent',
        entity_id: 'separate-parent',
        status: 'conflict',
        entity_version: null,
        error_code: 'sync_conflict',
        error_message: 'stale',
      },
    ],
  })
  const visible = command('visible', 'aggregate')
  visible.optimistic.display_name = 'Older eligible overlay'
  await kernel.commitLocalCommand(ticket, visible)
  for (let index = 0; index < 105; index++) {
    const newer = command(`blocked-${index}`, 'aggregate')
    newer.dependsOn = ['rejected-parent']
    await kernel.commitLocalCommand(ticket, newer)
  }
  let largestPage = 0
  const where = db.operationDelivery.where.bind(db.operationDelivery)
  db.operationDelivery.where = (...args) => {
    const clause = where(...args)
    const between = clause.between.bind(clause)
    clause.between = (...bounds) => {
      const collection = between(...bounds)
      const toArray = collection.toArray.bind(collection)
      collection.toArray = async (callback) => {
        const rows = await toArray()
        largestPage = Math.max(largestPage, rows.length)
        return callback ? callback(rows) : rows
      }
      return collection
    }
    return clause
  }
  assert.equal(
    (await kernel.readEntity(ticket, 'customer', 'aggregate')).optimistic.display_name,
    'Older eligible overlay',
  )
  assert.ok(largestPage > 0 && largestPage <= 100)
})

test('capture outcome reports committed through the existing atomic command batch', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  assert.equal(typeof kernel.commitLocalCommandsOutcome, 'function')
  assert.deepEqual(await kernel.commitLocalCommandsOutcome(ticket, [command()]), {
    status: 'committed',
    mutationIds: ['operation-A'],
  })
  assert.equal(await db.operationJournal.count(), 1)
  assert.equal(await db.operationDelivery.count(), 1)
})

test('capture outcome refuses nested transactions before writing', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  assert.equal(typeof kernel.commitLocalCommandsOutcome, 'function')
  await db.transaction('rw', db.tables, async () => {
    await assert.rejects(kernel.commitLocalCommandsOutcome(ticket, [command()]), /nested/i)
  })
  assert.equal(await db.operationJournal.count(), 0)
})

for (const kind of ['resolve', 'generic', 'quota']) {
  test(`capture outcome never relabels persisted after-scope ${kind} rejection`, async (t) => {
    const { db, kernel } = await setup(t)
    const ticket = await completedBaseline(db, kernel)
    const original = kernel.commitCommand.bind(kernel)
    let complete = false
    let aborted = false
    kernel.commitCommand = async (...args) => {
      const native = Dexie.currentTransaction.idbtrans
      native.addEventListener(
        'complete',
        () => {
          complete = true
        },
        { once: true },
      )
      native.addEventListener(
        'abort',
        () => {
          aborted = true
        },
        { once: true },
      )
      const id = await original(...args)
      await new Promise((resolve) => setTimeout(resolve, 20))
      if (kind === 'quota') throw new DOMException('private-canary', 'QuotaExceededError')
      if (kind === 'generic') throw new Error('private-canary')
      return id
    }
    await assert.rejects(kernel.commitLocalCommandsOutcome(ticket, [command()]))
    assert.equal(complete, true)
    assert.equal(aborted, false)
    assert.equal(await db.operationJournal.count(), 1)
  })
}

test('capture outcome keeps a hook rejection unknown when native abort is still pending', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  let aborted = false
  const fail = () => {
    Dexie.currentTransaction.idbtrans.addEventListener(
      'abort',
      () => {
        aborted = true
      },
      { once: true },
    )
    throw new DOMException('private-canary', 'QuotaExceededError')
  }
  db.operationEvents.hook('creating', fail)
  await assert.rejects(kernel.commitLocalCommandsOutcome(ticket, [command()]))
  assert.equal(aborted, false)
  db.operationEvents.hook('creating').unsubscribe(fail)
  assert.equal(await db.operationJournal.count(), 0)
  assert.equal(aborted, true)
})

for (const kind of ['quota', 'generic']) {
  test(`capture outcome reports only already observed native abort (${kind})`, async (t) => {
    const { db, kernel } = await setup(t)
    const ticket = await completedBaseline(db, kernel)
    const original = kernel.commitCommand.bind(kernel)
    let observed = false
    kernel.commitCommand = async (...args) => {
      const native = Dexie.currentTransaction.idbtrans
      await original(...args)
      // Test-only delayed scope failure after a REAL native abort. No synthetic
      // event dispatch or production wait; this does not claim typical quota ordering.
      const terminal = new Promise((resolve) =>
        native.addEventListener(
          'abort',
          () => {
            observed = true
            resolve()
          },
          { once: true },
        ),
      )
      native.abort()
      await terminal
      if (kind === 'quota') throw new DOMException('private-canary', 'QuotaExceededError')
      throw new Error('private-canary')
    }
    assert.deepEqual(await kernel.commitLocalCommandsOutcome(ticket, [command()]), {
      status: 'not_committed',
      reason: kind === 'quota' ? 'quota' : 'write_failure',
    })
    assert.equal(observed, true)
    assert.equal(await db.operationJournal.count(), 0)
    assert.equal(await db.operationDelivery.count(), 0)
    assert.equal(await db.operationEvents.count(), 0)
    kernel.commitCommand = original
    assert.equal((await kernel.commitLocalCommandsOutcome(ticket, [command()])).status, 'committed')
    assert.equal(await db.operationJournal.count(), 1)
  })
}

test('capture abort provenance is invocation-local when the same error object is reused after commit', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  const original = kernel.commitCommand.bind(kernel)
  const shared = new Error('private-reused-canary')
  kernel.commitCommand = async (...args) => {
    const native = Dexie.currentTransaction.idbtrans
    await original(...args)
    const terminal = new Promise((resolve) =>
      native.addEventListener('abort', resolve, { once: true }),
    )
    native.abort()
    await terminal
    throw shared
  }
  assert.equal(
    (await kernel.commitLocalCommandsOutcome(ticket, [command()])).status,
    'not_committed',
  )
  let completed = false
  kernel.commitCommand = async (...args) => {
    Dexie.currentTransaction.idbtrans.addEventListener(
      'complete',
      () => {
        completed = true
      },
      { once: true },
    )
    return original(...args)
  }
  await assert.rejects(
    kernel.commitLocalCommandsOutcome(ticket, [command()], () => {
      if (completed) throw shared
      return true
    }),
    (error) => error === shared,
  )
  assert.equal(await db.operationJournal.count(), 1)
})

test('capture grouped late abort preserves prior work and does not change legacy error semantics', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  await kernel.commitLocalCommand(ticket, command('prior', 'prior-customer'))
  const before = await db.operationJournal.toArray()
  const sequence = (await db.deviceControl.get('device')).localSequence
  const failure = new Error('private-legacy-canary')
  const fail = () => {
    throw failure
  }
  db.operationEvents.hook('creating', fail)
  await assert.rejects(
    kernel.commitLocalCommands(ticket, [command('legacy')]),
    (error) => error === failure,
  )
  await assert.rejects(
    kernel.commitLocalCommandsOutcome(ticket, [
      command('new-1', 'new-customer-1'),
      command('new-2', 'new-customer-2'),
    ]),
  )
  db.operationEvents.hook('creating').unsubscribe(fail)
  assert.deepEqual(await db.operationJournal.toArray(), before)
  assert.equal((await db.deviceControl.get('device')).localSequence, sequence)
})

for (const kind of ['wrapped', 'cycle', 'getter']) {
  test(`capture abort classification defensively handles ${kind} errors`, async (t) => {
    const { db, kernel } = await setup(t)
    const ticket = await completedBaseline(db, kernel)
    const original = kernel.commitCommand.bind(kernel)
    const error = new Error('private-canary')
    if (kind === 'wrapped') error.inner = new Dexie.QuotaExceededError('private-inner')
    if (kind === 'cycle') error.inner = error
    if (kind === 'getter')
      Object.defineProperty(error, 'inner', {
        get() {
          throw new Error('private-getter')
        },
      })
    kernel.commitCommand = async (...args) => {
      const native = Dexie.currentTransaction.idbtrans
      await original(...args)
      const terminal = new Promise((resolve) =>
        native.addEventListener('abort', resolve, { once: true }),
      )
      native.abort()
      await terminal
      throw error
    }
    assert.deepEqual(await kernel.commitLocalCommandsOutcome(ticket, [command()]), {
      status: 'not_committed',
      reason: kind === 'wrapped' ? 'quota' : 'write_failure',
    })
    assert.equal(await db.operationJournal.count(), 0)
  })
}

test('capture native observers are removed on settlement and noncapture installs none', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  const transaction = db.transaction.bind(db)
  const events = []
  db.transaction = (mode, tables, scope) =>
    transaction(mode, tables, async (tx) => {
      const native = tx.idbtrans
      const add = native.addEventListener.bind(native)
      const remove = native.removeEventListener.bind(native)
      native.addEventListener = (type, listener, options) => {
        events.push(['add', type, listener])
        return add(type, listener, options)
      }
      native.removeEventListener = (type, listener, options) => {
        events.push(['remove', type, listener])
        return remove(type, listener, options)
      }
      return scope(tx)
    })
  assert.equal((await kernel.commitLocalCommandsOutcome(ticket, [command()])).status, 'committed')
  const removed = events.filter((row) => row[0] === 'remove')
  assert.deepEqual(
    events.slice(0, 2).map((row) => row.slice(0, 2)),
    [
      ['add', 'abort'],
      ['add', 'complete'],
    ],
  )
  assert.deepEqual(
    removed.map((row) => row.slice(0, 2)),
    [
      ['remove', 'abort'],
      ['remove', 'complete'],
    ],
  )
  assert.equal(events[0][2], removed[0][2])
  assert.equal(events[1][2], removed[1][2])
  events.length = 0
  await kernel.commitLocalCommand(ticket, command('legacy-observer', 'other-customer'))
  assert.equal(events.filter((row) => row[0] === 'remove').length, 0)
})

test('capture missing native observation fails closed before action writes', async (t) => {
  const { db, kernel } = await setup(t)
  const ticket = await completedBaseline(db, kernel)
  const transaction = db.transaction.bind(db)
  db.transaction = (mode, tables, scope) =>
    transaction(mode, tables, async (tx) => {
      tx.idbtrans.addEventListener = () => {
        throw new Error('observer-unavailable')
      }
      return scope(tx)
    })
  await assert.rejects(
    kernel.commitLocalCommandsOutcome(ticket, [command()]),
    /observer-unavailable/,
  )
  assert.equal(await db.operationJournal.count(), 0)
})
