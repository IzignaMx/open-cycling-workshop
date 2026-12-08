import { createServer } from 'node:http'
import { once } from 'node:events'
import { expect, test, type Page } from '@playwright/test'

const marker = 'SYNTHETIC-PWA-SENSITIVE-RESPONSE-9c6187'

async function prepare(page: Page) {
  const cdp = await page.context().newCDPSession(page)
  await cdp.send('Network.enable')
  await cdp.send('Network.setCacheDisabled', { cacheDisabled: true })
  await page.goto('/')
  await page.evaluate(() => navigator.serviceWorker.ready)
  await expect
    .poll(() => page.evaluate(() => Boolean(navigator.serviceWorker.controller)))
    .toBe(true)
}

async function offlineAsset(page: Page, path: string) {
  const responsePromise = page.waitForResponse(
    (response) => response.url() === new URL(path, page.url()).href,
  )
  const bodyPromise = page.evaluate(async (url) => {
    const response = await fetch(url, { cache: 'no-store' })
    const blob = await response.blob()
    return {
      status: response.status,
      type: blob.type,
      bytes: Array.from(new Uint8Array(await blob.arrayBuffer())),
    }
  }, path)
  const [response, body] = await Promise.all([responsePromise, bodyPromise])
  expect(response.fromServiceWorker(), `${path} must come from the service worker`).toBe(true)
  expect(body.status).toBe(200)
  return body
}

test('browser and service worker cannot reach a separate synthetic loopback server', async ({
  page,
  context,
}) => {
  let requests = 0
  const decoy = createServer((_request, response) => {
    requests += 1
    response.writeHead(200, { 'access-control-allow-origin': '*' }).end('synthetic decoy')
  })
  decoy.listen(0, '127.0.0.1')
  await once(decoy, 'listening')
  try {
    const address = decoy.address()
    if (!address || typeof address === 'string') throw new Error('no decoy port')
    const url = `http://127.0.0.1:${address.port}/synthetic-decoy`
    await prepare(page)
    await expect.poll(() => context.serviceWorkers().length).toBeGreaterThan(0)
    const fromPage = await page.evaluate(async (target) => {
      try {
        return (await fetch(target)).status
      } catch {
        return 0
      }
    }, url)
    const worker = context.serviceWorkers()[0]
    if (!worker) throw new Error('service worker not found')
    const fromWorker = await worker.evaluate(async (target) => {
      try {
        return (await fetch(target)).status
      } catch {
        return 0
      }
    }, url)
    expect(fromWorker).not.toBe(200)
    expect(fromPage).not.toBe(200)
    expect(requests).toBe(0)
  } finally {
    decoy.close()
    await once(decoy, 'close')
  }
})

test('offline shell, manifest and icons come from the production service worker', async ({
  page,
  context,
}) => {
  await prepare(page)
  const manifestPath = await page.locator('link[rel="manifest"]').getAttribute('href')
  expect(manifestPath).toBeTruthy()
  expect(new URL(manifestPath!, page.url()).origin).toBe(new URL(page.url()).origin)
  await context.setOffline(true)
  const shell = await page.goto('/customers')
  expect(shell?.status()).toBe(200)
  expect(shell?.fromServiceWorker()).toBe(true)
  await expect(page.locator('link[rel="manifest"]')).toHaveCount(1)
  const manifestBody = await offlineAsset(page, manifestPath!)
  const manifest = JSON.parse(new TextDecoder().decode(new Uint8Array(manifestBody.bytes))) as {
    icons: Array<{ src: string; sizes: string; type: string }>
  }
  expect(manifest.icons.map((icon) => icon.sizes).sort()).toEqual(['192x192', '512x512'])
  for (const icon of manifest.icons) {
    expect(new URL(icon.src, page.url()).origin).toBe(new URL(page.url()).origin)
    const body = await offlineAsset(page, icon.src)
    expect(body.type).toContain('image/png')
    const dimensions = await page.evaluate(async (bytes) => {
      const image = await createImageBitmap(
        new Blob([new Uint8Array(bytes)], { type: 'image/png' }),
      )
      return [image.width, image.height]
    }, body.bytes)
    const size = Number(icon.sizes.split('x')[0])
    expect(dimensions).toEqual([size, size])
  }
})

test('synthetic sensitive API response never enters CacheStorage or works offline', async ({
  page,
  context,
}) => {
  await prepare(page)
  const api = await page.evaluate(async () => {
    const response = await fetch('/api/pwa-sensitive-test', { cache: 'no-store' })
    return { status: response.status, body: await response.text() }
  })
  expect(api.status).toBe(200)
  expect(api.body).toContain(marker)
  const findings = await page.evaluate(async (needle) => {
    const hits: string[] = []
    for (const name of await caches.keys()) {
      const cache = await caches.open(name)
      for (const request of await cache.keys()) {
        const response = await cache.match(request)
        if (
          request.url.includes('/api/pwa-sensitive-test') ||
          (await response?.clone().text())?.includes(needle)
        ) {
          hits.push(`${name}: ${request.url}`)
        }
      }
    }
    return hits
  }, marker)
  expect(findings).toEqual([])
  await context.setOffline(true)
  expect(
    await page.evaluate(async () => {
      try {
        await fetch('/api/pwa-sensitive-test', { cache: 'no-store' })
        return 'resolved'
      } catch {
        return 'rejected'
      }
    }),
  ).toBe('rejected')
})
