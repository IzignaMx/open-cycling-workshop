import test from 'node:test'
import assert from 'node:assert/strict'
import { createBrandingTransport } from '../../.tmp-branding/src/features/branding/transport.js'
const incarnation = '01900000-0000-7000-8000-000000000001'
const source = {
  token: 'synthetic',
  organizationId: 'org',
  locationId: 'loc',
  datasetIncarnation: incarnation,
  isCurrent: () => true,
}
const profile = {
  schema_version: 1,
  organization_id: 'org',
  location_id: 'loc',
  dataset_incarnation: incarnation,
  version: 0,
  display_name: 'Taller',
  palette_id: 'bosque',
  logo_state: 'none',
  logo: null,
  logo_diagnostic: null,
  updated_at: null,
  updated_by: null,
}
function response(url, value, status = 200, headers = {}) {
  const r = new Response(JSON.stringify(value), {
    status,
    headers: { 'content-type': 'application/json', 'cache-control': 'no-store', ...headers },
  })
  Object.defineProperty(r, 'url', { value: url })
  return r
}
test('branding uses captured private protocol1 URL with native fetch receiver', async () => {
  let called, init
  const http = createBrandingTransport({
    apiRealm: 'https://test.example/api/v1',
    fetch: function (url, options) {
      assert.equal(this, globalThis)
      called = url
      init = options
      return Promise.resolve(response(url, profile))
    },
  })
  assert.deepEqual(await http.read(source), profile)
  assert.equal(called, 'https://test.example/api/v1/locations/loc/branding')
  assert.equal(init.headers['X-OCWP-Write-Protocol'], '1')
  assert.equal(init.credentials, 'omit')
  assert.equal(init.cache, 'no-store')
})
test('branding rejects cross-scope/incarnation and uncacheable success', async () => {
  for (const value of [
    { ...profile, organization_id: 'other' },
    { ...profile, location_id: 'other' },
    { ...profile, dataset_incarnation: '01900000-0000-7000-8000-000000000002' },
  ]) {
    const http = createBrandingTransport({
      apiRealm: 'https://test.example/api/v1',
      fetch: async (url) => response(url, value),
    })
    await assert.rejects(http.read(source), (e) => e.code === 'invalid_response')
  }
  const http = createBrandingTransport({
    apiRealm: 'https://test.example/api/v1',
    fetch: async (url) => response(url, profile, 200, { 'cache-control': 'public' }),
  })
  await assert.rejects(http.read(source), (e) => e.code === 'invalid_response')
})
test('current 401/403 classified before untrusted or stalled body; stale denial inert', async () => {
  for (const status of [401, 403]) {
    const http = createBrandingTransport({
      apiRealm: 'https://test.example/api/v1',
      fetch: async (url) => {
        const r = new Response(new ReadableStream(), { status })
        Object.defineProperty(r, 'url', { value: url })
        return r
      },
    })
    await assert.rejects(http.read(source), (e) => e.status === status)
  }
  let current = true
  const http = createBrandingTransport({
    apiRealm: 'https://test.example/api/v1',
    fetch: async (url) => {
      current = false
      return response(url, {}, 401)
    },
  })
  await assert.rejects(
    http.read({ ...source, isCurrent: () => current }),
    (e) => e.code === 'stale_request',
  )
})
test('body cap enforced while streaming despite false content length', async () => {
  const http = createBrandingTransport({
    apiRealm: 'https://test.example/api/v1',
    fetch: async (url) => response(url, 'x'.repeat(393216), 200, { 'content-length': '1' }),
  })
  await assert.rejects(http.read(source), (e) => e.code === 'invalid_response')
})
test('save sends exactly one CAS; stale version refusal and malformed success never replay', async () => {
  for (const status of [409, 200]) {
    let calls = 0
    const http = createBrandingTransport({
      apiRealm: 'https://test.example/api/v1',
      fetch: async (url) => {
        calls++
        return response(
          url,
          status === 409
            ? { error: { code: 'stale_branding_version', message: 'private' } }
            : profile,
          status,
        )
      },
    })
    await assert.rejects(
      http.save(source, {
        expected_version: 0,
        display_name: 'Taller',
        palette_id: 'bosque',
        logo_png_base64: null,
      }),
    )
    assert.equal(calls, 1)
  }
})

const swatches = { primary: '#123456', secondary: '#AABBCC', highlight: '#DD0011', trim: '#0011EE' }
const requestV2 = {
  schema_version: 2,
  profile: {
    expected_version: 0,
    display_name: 'Taller',
    palette_id: 'bosque',
    logo_png_base64: null,
  },
  custom_palette: swatches,
}
const persisted = {
  ...profile,
  version: 1,
  updated_at: '2027-01-02T10:00:00Z',
  updated_by: 'A',
}
const envelope = { schema_version: 2, profile: persisted, custom_palette: swatches }

test('v2 read and deliberate full replacement use only the derived same-origin v2 endpoint', async () => {
  const { createBrandingTransportV2 } =
    await import('../../.tmp-branding/src/features/branding/transport.js')
  const sent = []
  const http = createBrandingTransportV2({
    apiRealm: 'https://test.example/api/v1',
    fetch: function (url, init) {
      assert.equal(this, globalThis)
      sent.push({ url, init })
      return Promise.resolve(response(url, envelope))
    },
  })
  assert.deepEqual(await http.read(source), envelope)
  const lower = { ...requestV2, custom_palette: { ...swatches, secondary: '#aabbcc' } }
  const write = http.save(source, lower)
  lower.custom_palette.trim = '#FFFFFF'
  assert.deepEqual(await write, envelope)
  assert.equal(sent.length, 2)
  for (const { url, init } of sent) {
    assert.equal(url, 'https://test.example/api/v2/locations/loc/branding')
    assert.equal(init.headers.Authorization, 'Bearer synthetic')
    assert.equal(init.headers['X-OCWP-Write-Protocol'], '1')
    assert.equal(init.credentials, 'omit')
    assert.equal(init.cache, 'no-store')
    assert.equal(init.redirect, 'error')
  }
  assert.equal(sent[0].init.method, 'GET')
  assert.equal(sent[1].init.method, 'PUT')
  assert.deepEqual(JSON.parse(sent[1].init.body), requestV2)
})

test('v2 cannot target alternate realms or send an implicit clear', async () => {
  const { createBrandingTransportV2 } =
    await import('../../.tmp-branding/src/features/branding/transport.js')
  let calls = 0
  const fetch = async (url) => {
    calls++
    return response(url, envelope)
  }
  for (const apiRealm of [
    'https://test.example/api/v2',
    'https://test.example/elsewhere/api/v1',
    'https://evil@test.example/api/v1',
    'https://test.example/api/v1?x=1',
    'https://test.example/api/v1#x',
    'https://test.example/api/v1/',
  ])
    assert.throws(() => createBrandingTransportV2({ apiRealm, fetch }))
  const http = createBrandingTransportV2({ apiRealm: 'https://test.example/api/v1', fetch })
  for (const value of [
    { schema_version: 2, profile: requestV2.profile },
    { ...requestV2, schema_version: 1 },
    { ...requestV2, profile: { ...requestV2.profile, expected_version: -1 } },
    { ...requestV2, custom_palette: { ...swatches, trim: undefined } },
    { ...requestV2, custom_palette: { ...swatches, trim: 'red' } },
    { ...requestV2, extra: true },
  ])
    await assert.rejects(
      async () => http.save(source, value),
      (e) => e.code === 'invalid_request',
    )
  assert.equal(calls, 0)
})

test('v2 write verifies the full custom-palette receipt and explicit null separately', async () => {
  const { createBrandingTransportV2 } =
    await import('../../.tmp-branding/src/features/branding/transport.js')
  const clear = { ...requestV2, custom_palette: null }
  for (const [payload, receipt] of [
    [requestV2, { ...envelope, custom_palette: null }],
    [requestV2, { ...envelope, custom_palette: { ...swatches, trim: '#FFFFFF' } }],
    [requestV2, { ...envelope, profile: { ...persisted, version: 2 } }],
    [requestV2, { ...envelope, profile: { ...persisted, organization_id: 'other' } }],
    [
      requestV2,
      {
        ...envelope,
        profile: { ...persisted, dataset_incarnation: '01900000-0000-7000-8000-000000000002' },
      },
    ],
    [clear, envelope],
  ]) {
    let calls = 0
    const http = createBrandingTransportV2({
      apiRealm: 'https://test.example/api/v1',
      fetch: async (url) => {
        calls++
        return response(url, receipt)
      },
    })
    await assert.rejects(
      async () => http.save(source, payload),
      (e) => e.code === 'invalid_response',
    )
    assert.equal(calls, 1)
  }
  const http = createBrandingTransportV2({
    apiRealm: 'https://test.example/api/v1',
    fetch: async (url) => response(url, { ...envelope, custom_palette: null }),
  })
  assert.deepEqual(await http.save(source, clear), { ...envelope, custom_palette: null })
})

test('v2 refusal, malformed response and network uncertainty never downgrade or replay', async () => {
  const { createBrandingTransportV2 } =
    await import('../../.tmp-branding/src/features/branding/transport.js')
  for (const status of [401, 403, 404, 409, 200, null]) {
    const urls = []
    const http = createBrandingTransportV2({
      apiRealm: 'https://test.example/api/v1',
      fetch: async (url) => {
        urls.push(url)
        if (status === null) throw new Error('network')
        return response(
          url,
          status === 200 ? persisted : { error: { code: 'branding_upgrade_required' } },
          status,
        )
      },
    })
    const expectedCode =
      status === 401
        ? 'invalid_session'
        : status === 403
          ? 'branding_denied'
          : status === 404 || status === 409
            ? 'branding_upgrade_required'
            : status === null
              ? 'network_error'
              : 'invalid_response'
    await assert.rejects(
      async () => http.read(source),
      (e) => e.code === expectedCode && e.status === (status === 200 ? null : status),
    )
    assert.deepEqual(urls, ['https://test.example/api/v2/locations/loc/branding'])
    urls.length = 0
    await assert.rejects(
      async () => http.save(source, requestV2),
      (e) => e.code === expectedCode && e.status === (status === 200 ? null : status),
    )
    assert.deepEqual(urls, ['https://test.example/api/v2/locations/loc/branding'])
  }
})

test('v2 keeps inherited current-scope, stream cap and private-response fences', async () => {
  const { createBrandingTransportV2 } =
    await import('../../.tmp-branding/src/features/branding/transport.js')
  for (const [value, headers] of [
    [{ ...envelope, profile: { ...persisted, location_id: 'other' } }, {}],
    [envelope, { 'cache-control': 'public' }],
    ['x'.repeat(393216), { 'content-length': '1' }],
  ]) {
    const http = createBrandingTransportV2({
      apiRealm: 'https://test.example/api/v1',
      fetch: async (url) => response(url, value, 200, headers),
    })
    await assert.rejects(http.read(source), (e) => e.code === 'invalid_response')
  }
  let current = true
  const http = createBrandingTransportV2({
    apiRealm: 'https://test.example/api/v1',
    fetch: async (url) => {
      current = false
      return response(url, envelope)
    },
  })
  await assert.rejects(
    http.read({ ...source, isCurrent: () => current }),
    (e) => e.code === 'stale_request',
  )
})
