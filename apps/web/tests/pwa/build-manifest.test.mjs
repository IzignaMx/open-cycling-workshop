import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { runInNewContext } from 'node:vm'
import { inflateSync } from 'node:zlib'

const dist = fileURLToPath(new URL('../../dist/', import.meta.url))

test('production manifest icons are local PNGs and included with the existing shell precache', () => {
  const manifest = JSON.parse(readFileSync(join(dist, 'manifest.webmanifest'), 'utf8'))
  assert.ok(manifest.name || manifest.short_name, 'production manifest must name the app')
  assert.equal(manifest.start_url, '/')
  assert.equal(manifest.display, 'standalone')
  assert.notEqual(manifest.prefer_related_applications, true)
  assert.ok(Array.isArray(manifest.icons), 'production manifest must declare icons')
  const urls = []
  for (const size of [192, 512]) {
    const icon = manifest.icons.find((candidate) => candidate.sizes === `${size}x${size}`)
    assert.ok(icon, `missing ${size}x${size} icon`)
    assert.equal(icon.type, 'image/png')
    assert.ok(!icon.purpose || icon.purpose.split(/\s+/).includes('any'))
    assert.match(icon.src, /^\/?[a-zA-Z0-9_-]+\.png$/)
    const png = readFileSync(join(dist, icon.src.replace(/^\//, '')))
    assert.deepEqual(png.subarray(0, 8), Buffer.from('89504e470d0a1a0a', 'hex'))
    assert.equal(png.toString('ascii', 12, 16), 'IHDR')
    assert.equal(png.readUInt32BE(16), size)
    assert.equal(png.readUInt32BE(20), size)
    const idat = []
    let offset = 8
    let ended = false
    while (offset < png.length) {
      const length = png.readUInt32BE(offset)
      const type = png.toString('ascii', offset + 4, offset + 8)
      assert.ok(offset + 12 + length <= png.length, `truncated PNG ${icon.src}`)
      if (type === 'IDAT') idat.push(png.subarray(offset + 8, offset + 8 + length))
      offset += length + 12
      if (type === 'IEND') {
        ended = true
        break
      }
    }
    assert.ok(ended && offset === png.length && idat.length > 0, `invalid PNG ${icon.src}`)
    assert.ok(inflateSync(Buffer.concat(idat)).length > 0, `empty PNG ${icon.src}`)
    urls.push(icon.src.replace(/^\//, ''))
  }

  let precache
  let navigation
  let cleaned = false
  const workbox = {
    clientsClaim() {},
    precacheAndRoute(entries) {
      precache = entries
    },
    cleanupOutdatedCaches() {
      cleaned = true
    },
    createHandlerBoundToURL(url) {
      return url
    },
    NavigationRoute: class {
      constructor(handler, options) {
        this.handler = handler
        this.options = options
      }
    },
    registerRoute(route) {
      navigation = route
    },
  }
  const self = {
    define(_dependencies, factory) {
      factory(workbox)
    },
    skipWaiting() {},
  }
  runInNewContext(readFileSync(join(dist, 'sw.js'), 'utf8'), { self, define: self.define })
  const entries = new Map(precache.map(({ url, revision }) => [url, revision]))
  for (const url of ['index.html', 'manifest.webmanifest', 'registerSW.js', ...urls]) {
    assert.ok(entries.has(url), `${url} is not precached`)
    assert.ok(entries.get(url), `${url} must be revisioned`)
  }
  assert.ok([...entries.keys()].some((url) => /^assets\/.*\.js$/.test(url)))
  assert.ok([...entries.keys()].some((url) => /^assets\/.*\.css$/.test(url)))
  assert.equal(cleaned, true)
  assert.equal(navigation.handler, '/index.html')
  for (const url of ['/api/v1/test', '/health/ready', '/%61pi/v1/test']) {
    assert.ok(
      navigation.options.denylist.some((pattern) => pattern.test(url)),
      url,
    )
  }
  assert.ok(!navigation.options.denylist.some((pattern) => pattern.test('/customers')))
})
