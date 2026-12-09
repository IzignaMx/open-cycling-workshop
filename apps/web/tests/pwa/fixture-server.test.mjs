import assert from 'node:assert/strict'
import { once } from 'node:events'
import { request } from 'node:http'
import test from 'node:test'
import { createFixtureServer, sensitiveMarker } from '../../tools/pwa-fixture-server.mjs'

async function send(port, path, method = 'GET') {
  return new Promise((resolve, reject) => {
    const req = request({ host: '127.0.0.1', port, path, method }, (res) => {
      let body = ''
      res.setEncoding('utf8')
      res.on('data', (chunk) => {
        body += chunk
      })
      res.on('end', () => resolve({ status: res.statusCode, body }))
    })
    req.on('connect', (res, socket) => {
      socket.destroy()
      resolve({ status: res.statusCode, body: '' })
    })
    req.on('error', reject)
    req.end()
  })
}

test('fixture serves only built files and synthetic API; never proxies', async () => {
  const server = createFixtureServer()
  server.listen(0, '127.0.0.1')
  await once(server, 'listening')
  try {
    const port = server.address().port
    assert.equal((await send(port, '/')).status, 200)
    const api = await send(port, '/api/pwa-sensitive-test')
    assert.equal(api.status, 200)
    assert.ok(api.body.includes(sensitiveMarker))
    assert.equal((await send(port, '/api/v1/users')).status, 404)
    assert.equal((await send(port, `http://127.0.0.1:${port}/index.html`)).status, 200)
    assert.equal((await send(port, 'http://127.0.0.1:8000/api/v1/users')).status, 403)
    assert.equal((await send(port, 'example.com:443', 'CONNECT')).status, 403)
    assert.equal((await send(port, '/%2e%2e/package.json')).status, 404)
  } finally {
    server.close()
    await once(server, 'close')
  }
})
