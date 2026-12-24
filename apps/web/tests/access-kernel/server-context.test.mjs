import test from 'node:test'
import assert from 'node:assert/strict'
import { createServerContextAdapter } from '../../.tmp-kernel/src/access-kernel/server-context.js'
import * as kernelContext from '../../.tmp-kernel/src/access-kernel/context.js'
const now = Date.parse('2026-10-14T10:00:00Z')
const realm = 'https://example.test/api/v1'
const identity = () => ({
  apiRealm: realm,
  organizationId: 'org',
  userId: 'A',
  selectedLocationId: 'loc',
  deviceGeneration: 1,
  tabAttemptId: 'attempt',
  sessionHandle: 'session-A',
})
const wire = () => ({
  protocol: 1,
  principal: { api_realm: null, organization_id: 'org', user_id: 'A' },
  account_location_id: 'loc',
  selected_location_id: 'loc',
  capabilities: ['customers.read'],
  authorization_epoch: 'a'.repeat(43),
  policy_revision: 'ocwp-access-baseline-2',
  dataset_incarnation: '0199ba00-0000-7000-8000-000000000001',
  verified_at: new Date(now).toISOString(),
  offline_until: new Date(now + 3600000).toISOString(),
  snapshot_protocol: null,
})
function response(body = wire(), options = {}) {
  return {
    ok: true,
    status: 200,
    redirected: false,
    url: `${realm}/auth/context?selected_location_id=loc`,
    headers: new Headers({ 'content-type': 'application/json', 'cache-control': 'no-store' }),
    json: async () => body,
    body: new ReadableStream({
      async start(controller) {
        const value = options.json ? await options.json() : body
        controller.enqueue(new TextEncoder().encode(JSON.stringify(value)))
        controller.close()
      },
    }),
    ...options,
  }
}
function setup(fetch = async () => response(), clock = () => now) {
  return createServerContextAdapter({ apiRealm: realm, fetch, now: clock })
}
const request = (adapter, overrides = {}) =>
  adapter.verify({
    identity: identity(),
    bearerToken: 'captured-token-A',
    isCurrent: () => true,
    ...overrides,
  })
// Every refusal except a device clock mismatch is the same opaque error with no detail.
function opaque(error) {
  assert.equal(error.constructor, Error)
  assert.equal(error.message, 'Server context verification failed')
  assert.ok(!(error instanceof kernelContext.ServerContextClockError))
  return true
}
// The device clock mismatch is a fresh, fixed and detail-free typed error.
function clockMismatch(error) {
  assert.equal(error.name, 'ServerContextClockError')
  assert.equal(error.message, 'Server context lease does not match the device clock')
  assert.ok(error instanceof kernelContext.ServerContextClockError)
  assert.deepEqual(Object.keys(error), ['name'])
  assert.equal(error.cause, undefined)
  // Created by the adapter, not the instance thrown while validating the body.
  assert.ok(!String(error.stack).includes('validateVerifiedContext'))
  return true
}
test('null server realm binds to configured realm and null snapshot never activates', async () => {
  const result = await request(setup())
  assert.equal(result.state, 'BASELINE_REQUIRED')
  assert.equal(result.context.principal.apiRealm, realm)
  assert.deepEqual(result.context.capabilities, ['customers.read'])
  assert.equal(result.context.snapshotProtocol, null)
  assert.ok(Object.isFrozen(result.context.capabilities))
  assert.ok(!JSON.stringify(result).includes('captured-token'))
})
for (const [name, mutate] of [
  [
    'extra wire field',
    (v) => {
      v.role = 'owner'
    },
  ],
  [
    'missing nullable field',
    (v) => {
      delete v.account_location_id
    },
  ],
  [
    'extra principal field',
    (v) => {
      v.principal.role = 'owner'
    },
  ],
  [
    'realm injection',
    (v) => {
      v.principal.api_realm = realm
    },
  ],
  [
    'user mismatch',
    (v) => {
      v.principal.user_id = 'B'
    },
  ],
  [
    'organization mismatch',
    (v) => {
      v.principal.organization_id = 'foreign'
    },
  ],
  [
    'location mismatch',
    (v) => {
      v.selected_location_id = 'foreign'
    },
  ],
  [
    'account scope mismatch',
    (v) => {
      v.account_location_id = 'foreign'
    },
  ],
  [
    'missing principal',
    (v) => {
      v.principal = null
    },
  ],
  [
    'invalid protocol',
    (v) => {
      v.protocol = '1'
    },
  ],
  [
    'future policy',
    (v) => {
      v.policy_revision = 'future'
    },
  ],
  [
    'unknown snapshot protocol',
    (v) => {
      v.snapshot_protocol = 'baseline-v2'
    },
  ],
  [
    'wildcard',
    (v) => {
      v.capabilities = ['*']
    },
  ],
  [
    'duplicate grant',
    (v) => {
      v.capabilities = ['orders.read', 'orders.read']
    },
  ],
  [
    'wrong grant type',
    (v) => {
      v.capabilities = [false]
    },
  ],
  [
    'empty epoch',
    (v) => {
      v.authorization_epoch = ''
    },
  ],
  [
    'expired lease',
    (v) => {
      v.offline_until = new Date(now).toISOString()
    },
  ],
  [
    'unbounded lease',
    (v) => {
      v.offline_until = new Date(now + 28800001).toISOString()
    },
  ],
  [
    'unbounded lease that also starts after the device clock',
    (v) => {
      v.verified_at = new Date(now + 1).toISOString()
      v.offline_until = new Date(now + 1 + 28800001).toISOString()
    },
  ],
  [
    'lease ending before it starts',
    (v) => {
      v.offline_until = new Date(now - 1000).toISOString()
    },
  ],
  [
    'normalized bad date',
    (v) => {
      v.verified_at = '2026-02-30T00:00:00Z'
    },
  ],
  [
    'ambiguous local date',
    (v) => {
      v.verified_at = '2026-10-14T10:00:00'
    },
  ],
])
  test(`fails closed: ${name}`, async () => {
    const body = wire()
    mutate(body)
    await assert.rejects(request(setup(async () => response(body))), opaque)
  })
test('a malformed body fails closed with the opaque error, never a clock mismatch', async () => {
  for (const body of [null, [], 'text', 7])
    await assert.rejects(request(setup(async () => response(body))), opaque)
  const text = new ReadableStream({
    start(controller) {
      controller.enqueue(new TextEncoder().encode('{not json'))
      controller.close()
    },
  })
  await assert.rejects(request(setup(async () => response(wire(), { body: text }))), opaque)
})
for (const [name, mutate] of [
  [
    'a verification time one millisecond later than the device clock',
    (v) => {
      v.verified_at = new Date(now + 1).toISOString()
    },
  ],
  [
    'a lease ending exactly at the device clock',
    (v) => {
      v.verified_at = new Date(now - 1000).toISOString()
      v.offline_until = new Date(now).toISOString()
    },
  ],
])
  test(`reports a device clock mismatch instead of the opaque failure: ${name}`, async () => {
    const body = wire()
    mutate(body)
    await assert.rejects(request(setup(async () => response(body))), clockMismatch)
  })
test('a verification time equal to the device clock is accepted without tolerance', async () => {
  const body = { ...wire(), verified_at: new Date(now).toISOString() }
  assert.equal((await request(setup(async () => response(body)))).state, 'BASELINE_REQUIRED')
})
test('the clock mismatch error never reflects the bearer, the URL or any body value', async () => {
  const body = { ...wire(), verified_at: new Date(now + 5000).toISOString() }
  const error = await request(setup(async () => response(body))).then(
    () => assert.fail('the context was accepted'),
    (failure) => failure,
  )
  clockMismatch(error)
  const rendered = [error.message, error.stack, String(error), JSON.stringify(error)].join('\n')
  for (const value of [
    'captured-token-A',
    realm,
    body.verified_at,
    body.offline_until,
    body.authorization_epoch,
    body.dataset_incarnation,
  ])
    assert.ok(!rendered.includes(value), `the typed error leaked ${value}`)
})
test('empty, write-only and asymmetric literal grants are never expanded', async () => {
  for (const capabilities of [[], ['orders.write'], ['sync.pull', 'customers.read']]) {
    const body = { ...wire(), capabilities, account_location_id: null }
    const result = await request(setup(async () => response(body)))
    assert.deepEqual(result.context.capabilities, capabilities)
  }
})
test('checks expected epoch without computing authority from client claims', async () => {
  await assert.rejects(
    request(setup(), { identity: { ...identity(), expectedAuthorizationEpoch: 'b'.repeat(43) } }),
  )
})
test('captures token, identity and configured destination before async work', async () => {
  let release
  const barrier = new Promise((resolve) => {
    release = resolve
  })
  let observed
  const adapter = setup(async (url, init) => {
    observed = { url, init }
    await barrier
    return response()
  })
  const input = { identity: identity(), bearerToken: 'captured-token-A', isCurrent: () => true }
  const pending = adapter.verify(input)
  input.identity.userId = 'B'
  input.bearerToken = 'new-token-B'
  release()
  const result = await pending
  assert.equal(result.identity.userId, 'A')
  assert.equal(observed.init.headers.Authorization, 'Bearer captured-token-A')
  assert.equal(observed.url, `${realm}/auth/context?selected_location_id=loc`)
  for (const [key, value] of Object.entries({
    cache: 'no-store',
    redirect: 'error',
    credentials: 'omit',
    referrerPolicy: 'no-referrer',
  }))
    assert.equal(observed.init[key], value)
})
test('late response cannot supersede a newer request, even same generation', async () => {
  let release
  const barrier = new Promise((resolve) => {
    release = resolve
  })
  let calls = 0
  const adapter = setup(async () => {
    if (++calls === 1) await barrier
    return response()
  })
  const old = request(adapter)
  assert.equal((await request(adapter)).state, 'BASELINE_REQUIRED')
  release()
  await assert.rejects(old)
})
for (const boundary of ['fetch', 'body'])
  for (const field of [
    'deviceGeneration',
    'tabAttemptId',
    'sessionHandle',
    'userId',
    'apiRealm',
    'organizationId',
    'selectedLocationId',
    'expectedAuthorizationEpoch',
  ])
    test(`rejects changed ${field} during ${boundary}`, async () => {
      const active = { ...identity(), expectedAuthorizationEpoch: 'a'.repeat(43) }
      let release
      const barrier = new Promise((resolve) => {
        release = resolve
      })
      const adapter = setup(async () => {
        if (boundary === 'fetch') await barrier
        return response(wire(), {
          json: async () => {
            if (boundary === 'body') await barrier
            return wire()
          },
        })
      })
      const pending = request(adapter, {
        identity: active,
        isCurrent: (captured) =>
          Object.keys(captured).every((key) => captured[key] === active[key]),
      })
      await Promise.resolve()
      active[field] = field === 'deviceGeneration' ? 2 : 'changed'
      release()
      await assert.rejects(pending)
    })
test('invalidation rejects pending verification', async () => {
  let release
  const barrier = new Promise((resolve) => {
    release = resolve
  })
  const adapter = setup(async () => {
    await barrier
    return response()
  })
  const pending = request(adapter)
  adapter.invalidate()
  release()
  await assert.rejects(pending)
})
for (const options of [
  { redirected: true },
  { url: 'https://foreign.test' },
  { ok: false, status: 401 },
  { headers: new Headers({ 'content-type': 'application/json' }) },
  { headers: new Headers({ 'content-type': 'text/html', 'cache-control': 'no-store' }) },
])
  test('rejects unsafe transport response', async () => {
    await assert.rejects(request(setup(async () => response(wire(), options))))
  })
test('sanitizes transport failures containing sensitive information', async () => {
  await assert.rejects(
    request(
      setup(async () => {
        throw new Error('captured-token-A')
      }),
    ),
    { message: 'Server context verification failed' },
  )
})
test('rejects clock rollback and expiry while reading body', async () => {
  for (const finish of [now - 1, now + 3600000, NaN]) {
    let ticks = 0
    await assert.rejects(request(setup(undefined, () => (++ticks === 1 ? now : finish))))
  }
})
test('only a lease already over when the body is read is a clock mismatch', async () => {
  for (const [finish, verdict] of [
    [now + 3600000, clockMismatch],
    [now - 1, opaque],
    [NaN, opaque],
  ]) {
    let ticks = 0
    await assert.rejects(request(setup(undefined, () => (++ticks === 1 ? now : finish))), verdict)
  }
})
test('microsecond expiry truncates conservatively and UTC offset is accepted', async () => {
  const body = {
    ...wire(),
    verified_at: '2026-10-14T10:00:00.000000+00:00',
    offline_until: '2026-10-14T10:01:00.123999Z',
  }
  assert.equal(
    (await request(setup(async () => response(body)))).context.offlineUntil,
    '2026-10-14T10:01:00.123Z',
  )
})
for (const badRealm of [
  `${realm}/`,
  `${realm}?token=x`,
  'https://user:password@example.test/api/v1',
  'https://EXAMPLE.test/api/v1',
  'javascript:alert(1)',
])
  test('rejects noncanonical configured realm', () => {
    assert.throws(() => createServerContextAdapter({ apiRealm: badRealm, fetch, now: () => now }))
  })
test('mismatched configured realm never sends credentials', async () => {
  let sent = false
  await assert.rejects(
    request(
      setup(async () => {
        sent = true
        return response()
      }),
      { identity: { ...identity(), apiRealm: 'https://other.test/api/v1' } },
    ),
  )
  assert.equal(sent, false)
})

test('sanitizes an injected clock failure', async () => {
  await assert.rejects(
    request(
      setup(undefined, () => {
        throw new Error('sensitive clock detail')
      }),
    ),
    { message: 'Server context verification failed' },
  )
})

test('actual administration concrete multi-segment grants survive literally', async () => {
  // Literal capabilities emitted by the actual FastAPI seeded administration identity.
  const capabilities = [
    'bicycles.read',
    'bicycles.write',
    'customers.read',
    'customers.write',
    'inventory.read',
    'inventory.write',
    'locations.create',
    'locations.read',
    'orders.read',
    'orders.write',
    'sync.pull',
    'sync.push',
    'users.credentials.reset',
    'users.grants.write',
    'users.read',
    'users.sessions.revoke',
    'users.write',
  ]
  const result = await request(setup(async () => response({ ...wire(), capabilities })))
  assert.deepEqual(result.context.capabilities, capabilities)
  assert.equal(result.context.snapshotProtocol, null)
  assert.equal(result.state, 'BASELINE_REQUIRED')
})
for (const grant of ['users..read', 'users.credentials.*', '.users.read', 'users.read.', 'users'])
  test(`concrete grant grammar rejects ${grant}`, async () => {
    await assert.rejects(request(setup(async () => response({ ...wire(), capabilities: [grant] }))))
  })

test('supported advertisement is preserved with provenance but transport alone never activates', async () => {
  const body = { ...wire(), snapshot_protocol: 'baseline-v1' }
  const result = await request(setup(async () => response(body)))
  assert.equal(result.context.snapshotProtocol, 'baseline-v1')
  assert.equal(result.context.datasetIncarnation, body.dataset_incarnation)
  assert.equal(result.context.policyRevision, 'ocwp-access-baseline-2')
  assert.equal(result.state, 'BASELINE_REQUIRED')
  assert.ok(Object.isFrozen(result.context))
})

test('context reads enforce streamed byte limit before parsing or retaining a response', async () => {
  let cancelled = false
  const stream = new ReadableStream({
    start(c) {
      c.enqueue(new TextEncoder().encode(' '.repeat(16385)))
    },
    cancel() {
      cancelled = true
    },
  })
  await assert.rejects(request(setup(async () => response(wire(), { body: stream }))))
  assert.equal(cancelled, true)
})
