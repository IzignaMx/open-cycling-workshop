import test from 'node:test'
import assert from 'node:assert/strict'
import {
  contextKey,
  nextContextState,
  principalKey,
  validateVerifiedContext,
} from '../../.tmp-kernel/src/access-kernel/context.js'
import * as kernelContext from '../../.tmp-kernel/src/access-kernel/context.js'
import { canonicalJson, entityCapability } from '../../.tmp-kernel/src/access-kernel/operations.js'
const now = Date.parse('2026-10-14T10:00:00Z')
const valid = () => ({
  protocol: 1,
  principal: { apiRealm: 'https://example.test/api/v1', organizationId: 'org', userId: 'A' },
  accountLocationId: 'loc',
  selectedLocationId: 'loc',
  capabilities: ['customers.read'],
  authorizationEpoch: 'server-epoch'.padEnd(43, '_'),
  policyRevision: 'ocwp-access-baseline-2',
  datasetIncarnation: '0199ba00-0000-7000-8000-000000000001',
  verifiedAt: new Date(now).toISOString(),
  offlineUntil: new Date(now + 3_600_000).toISOString(),
  snapshotProtocol: null,
})

test('tuple encoding cannot collide on unconstrained delimiters', () => {
  assert.notEqual(
    principalKey({ apiRealm: 'x|y', organizationId: 'z', userId: 'q' }),
    principalKey({ apiRealm: 'x', organizationId: 'y|z', userId: 'q' }),
  )
  assert.equal(
    contextKey({ ...valid(), capabilities: ['b', 'a'] }),
    contextKey({ ...valid(), capabilities: ['a', 'b'] }),
  )
})
for (const [name, mutate] of [
  [
    'raw wildcard metadata',
    (value) => {
      value.capabilities = ['*']
    },
  ],
  [
    'duplicate capabilities',
    (value) => {
      value.capabilities = ['a', 'a']
    },
  ],
  [
    'unselected organization scope',
    (value) => {
      value.accountLocationId = null
      value.selectedLocationId = ''
    },
  ],
  [
    'outside account location',
    (value) => {
      value.selectedLocationId = 'foreign'
    },
  ],
  [
    'expired offline lease',
    (value) => {
      value.offlineUntil = value.verifiedAt
    },
  ],
  [
    'unbounded offline lease',
    (value) => {
      value.offlineUntil = new Date(now + 86_400_000).toISOString()
    },
  ],
  [
    'API URL carrying credentials',
    (value) => {
      value.principal.apiRealm = 'https://user:password@example.test/api/v1'
    },
  ],
  [
    'API URL carrying query',
    (value) => {
      value.principal.apiRealm += '?token=secret'
    },
  ],
  [
    'unsupported protocol',
    (value) => {
      value.protocol = 2
    },
  ],
])
  test(`context rejects ${name}`, () => {
    const value = valid()
    mutate(value)
    assert.throws(() => validateVerifiedContext(value, now))
  })

// Only the two timing relations with the device clock have their own typed, detail-free
// refusal; the accepted set is unchanged and every other invalid context stays generic.
const clockMessage = 'Server context lease does not match the device clock'
const eightHours = 8 * 3_600_000
const instant = (offset) => new Date(now + offset).toISOString()
function refusal(value, clock = now) {
  try {
    validateVerifiedContext(value, clock)
  } catch (error) {
    return error
  }
  return assert.fail('the context was accepted')
}
function assertClockRefusal(error) {
  assert.equal(error.name, 'ServerContextClockError')
  assert.equal(error.message, clockMessage)
  assert.ok(error instanceof kernelContext.ServerContextClockError)
  assert.ok(error instanceof Error)
  assert.deepEqual(Object.keys(error), ['name'])
  assert.equal(error.cause, undefined)
}
function assertGenericRefusal(error, message) {
  assert.equal(error.constructor, Error)
  assert.equal(error.message, message)
  assert.ok(!(error instanceof kernelContext.ServerContextClockError))
}

test('a verification time one millisecond later than the device clock is the typed clock refusal', () => {
  assertClockRefusal(refusal({ ...valid(), verifiedAt: instant(1) }))
})
test('a lease ending exactly at the device clock is the typed clock refusal', () => {
  assertClockRefusal(refusal({ ...valid(), verifiedAt: instant(-1), offlineUntil: instant(0) }))
})
test('a lease that ended before the device clock is the typed clock refusal', () => {
  assertClockRefusal(
    refusal({ ...valid(), verifiedAt: instant(-7_200_000), offlineUntil: instant(-1) }),
  )
})
test('the typed clock refusal carries no value of the refused context', () => {
  const value = {
    ...valid(),
    verifiedAt: instant(5_000),
    accountLocationId: 'confidential-location',
    selectedLocationId: 'confidential-location',
  }
  const error = refusal(value)
  assertClockRefusal(error)
  const rendered = [error.message, error.stack, String(error), JSON.stringify(error)].join('\n')
  for (const secret of [
    'confidential-location',
    value.verifiedAt,
    value.offlineUntil,
    value.authorizationEpoch,
    value.datasetIncarnation,
    value.principal.apiRealm,
  ])
    assert.ok(!rendered.includes(secret), `the typed error leaked ${secret}`)
})
test('no clock tolerance: a verification time equal to the device clock is accepted', () => {
  validateVerifiedContext({ ...valid(), verifiedAt: instant(0), offlineUntil: instant(1) }, now)
  validateVerifiedContext({ ...valid(), verifiedAt: instant(-1), offlineUntil: instant(1) }, now)
})
test('a lease of exactly eight hours is accepted, and one millisecond more is not', () => {
  // Pins the lease bound itself: a lease that ends eight hours after it starts is the longest
  // accepted one, and it is still valid while the device clock has not reached its end.
  validateVerifiedContext(
    { ...valid(), verifiedAt: instant(-eightHours), offlineUntil: instant(0) },
    now - 1,
  )
  assertGenericRefusal(
    refusal({ ...valid(), verifiedAt: instant(-eightHours), offlineUntil: instant(1) }),
    'Expired or invalid server context lease',
  )
})
for (const [name, patch, message] of [
  [
    'a lease longer than eight hours',
    { verifiedAt: instant(-1_000), offlineUntil: instant(eightHours - 999) },
    'Expired or invalid server context lease',
  ],
  [
    'a lease longer than eight hours that also starts after the device clock',
    { verifiedAt: instant(1), offlineUntil: instant(eightHours + 2) },
    'Expired or invalid server context lease',
  ],
  [
    'a lease that ends before it starts and also starts after the device clock',
    { verifiedAt: instant(2_000), offlineUntil: instant(1_000) },
    'Expired or invalid server context lease',
  ],
  [
    'a lease that ends when it starts and before the device clock',
    { verifiedAt: instant(-1_000), offlineUntil: instant(-1_000) },
    'Expired or invalid server context lease',
  ],
  [
    'an unparseable verification time',
    { verifiedAt: 'not-a-date' },
    'Expired or invalid server context lease',
  ],
  [
    'an unparseable lease end',
    { offlineUntil: 'not-a-date' },
    'Expired or invalid server context lease',
  ],
  [
    'an unsupported snapshot protocol that also starts after the device clock',
    { verifiedAt: instant(1), snapshotProtocol: 'baseline-v0' },
    'Unsupported baseline protocol',
  ],
  [
    'an unsupported policy revision that also starts after the device clock',
    { verifiedAt: instant(1), policyRevision: 'ocwp-access-baseline-1' },
    'Invalid verified server context',
  ],
  [
    'a noncanonical realm that also starts after the device clock',
    {
      verifiedAt: instant(1),
      principal: { apiRealm: 'https://example.test/api/v1/', organizationId: 'org', userId: 'A' },
    },
    'Invalid canonical API realm',
  ],
  [
    'a location scope mismatch that also ended before the device clock',
    { verifiedAt: instant(-2_000), offlineUntil: instant(-1_000), accountLocationId: 'foreign' },
    'Verified location scope mismatch',
  ],
  [
    'a wildcard grant that also starts after the device clock',
    { verifiedAt: instant(1), capabilities: ['*'] },
    'Expected normalized concrete server capabilities',
  ],
])
  test(`${name} keeps the generic refusal and is not a clock refusal`, () => {
    assertGenericRefusal(refusal({ ...valid(), ...patch }), message)
  })
test('a device clock that is not finite keeps the generic refusal', () => {
  for (const clock of [NaN, Infinity])
    assertGenericRefusal(refusal(valid(), clock), 'Expired or invalid server context lease')
})

test('pure state machine has no login-to-ready or baseline activation shortcut', () => {
  assert.equal(nextContextState('LOCKED', 'verify'), 'VERIFYING')
  assert.equal(nextContextState('VERIFYING', 'needs_baseline'), 'BASELINE_REQUIRED')
  assert.throws(() => nextContextState('LOCKED', 'verified_complete'), /Invalid/)
  assert.throws(() => nextContextState('BASELINE_REQUIRED', 'verified_complete'), /Invalid/)
  assert.equal(nextContextState('VERIFYING', 'verified_complete'), 'READY')
  assert.equal(nextContextState('READY', 'offline'), 'OFFLINE_READY')
  assert.throws(() => nextContextState('LOCKED', 'offline'), /Invalid/)
})
test('canonical JSON rejects lossy serialization and unknown entities', () => {
  assert.equal(
    canonicalJson({ z: 1, a: { c: 2, b: 3 } }),
    canonicalJson({ a: { b: 3, c: 2 }, z: 1 }),
  )
  for (const value of [
    { omitted: undefined },
    { invalid: NaN },
    new Date(),
    [undefined],
    [Infinity],
    1n,
  ])
    assert.throws(() => canonicalJson(value), /Invalid JSON/)
  for (const entity of ['unknown', '__proto__', 'constructor', 'toString'])
    assert.throws(() => entityCapability(entity, 'read'), /Unknown/)
})
