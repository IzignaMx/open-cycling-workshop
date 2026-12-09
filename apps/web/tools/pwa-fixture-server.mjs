import { createReadStream, existsSync, realpathSync, statSync } from 'node:fs'
import { createServer } from 'node:http'
import { extname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

export const sensitiveMarker = 'SYNTHETIC-PWA-SENSITIVE-RESPONSE-9c6187'
const dist = fileURLToPath(new URL('../dist/', import.meta.url))
const types = {
  '.html': 'text/html',
  '.js': 'text/javascript',
  '.css': 'text/css',
  '.png': 'image/png',
  '.webmanifest': 'application/manifest+json',
  '.svg': 'image/svg+xml',
}

export function createFixtureServer() {
  const server = createServer((req, res) => {
    if (req.method !== 'GET') {
      res.writeHead(405).end()
      return
    }
    const origin = `http://127.0.0.1:${server.address().port}`
    let url
    try {
      url = new URL(req.url, origin)
    } catch {
      res.writeHead(403).end()
      return
    }
    if (url.origin !== origin || req.headers.host !== url.host) {
      res.writeHead(403).end()
      return
    }
    if (url.pathname === '/api/pwa-sensitive-test' && !url.search) {
      res.writeHead(200, { 'content-type': 'application/json', 'cache-control': 'no-store' })
      res.end(JSON.stringify({ marker: sensitiveMarker }))
      return
    }
    const path = url.pathname === '/' ? '/index.html' : url.pathname
    if (!/^\/(?:[A-Za-z0-9_-]+\.[A-Za-z0-9]+|assets\/[A-Za-z0-9_.-]+)$/.test(path)) {
      res.writeHead(404).end()
      return
    }
    const file = join(dist, path.slice(1))
    if (!existsSync(file) || !statSync(file).isFile()) {
      res.writeHead(404).end()
      return
    }
    res.writeHead(200, {
      'content-type': types[extname(file)] || 'application/octet-stream',
      'cache-control': 'no-store',
    })
    createReadStream(file).pipe(res)
  })
  server.on('connect', (_req, socket) => {
    socket.end('HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n')
  })
  return server
}

if (
  process.argv[1] &&
  realpathSync(fileURLToPath(import.meta.url)) === realpathSync(process.argv[1])
) {
  createFixtureServer().listen(5189, '127.0.0.1')
}
