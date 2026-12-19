import { expect, test } from '@playwright/test'
import {
  labels,
  contrast,
  appearance,
  assertBoundary,
  assertKeyboardFocus,
  assertPaintedKeyboardFocus,
  trackFailedRequests,
} from './login-appearance'

test.beforeEach(({ page }) => {
  trackFailedRequests(page)
})

test('a page without its application stylesheet is named before any contrast is measured', async ({
  page,
}) => {
  await page.route('**/assets/*.css', (route) => route.abort('connectionreset'))
  await page.goto('/')
  await expect(appearance(page, labels[0]!)).rejects.toThrow(
    /Application stylesheet not applied.*ERR_CONNECTION_RESET/,
  )
})

test('a readable but empty application stylesheet is diagnosed before contrast measurement', async ({
  context,
}) => {
  // Use an untracked page so the error can distinguish no observations from no listener.
  const page = await context.newPage()
  await page.route('**/assets/*.css', (route) =>
    route.fulfill({ status: 200, contentType: 'text/css', body: '' }),
  )
  const [stylesheet] = await Promise.all([
    page.waitForResponse((response) => response.request().resourceType() === 'stylesheet'),
    page.goto('/'),
  ])
  expect(stylesheet.status()).toBe(200)
  expect(await stylesheet.text()).toBe('')
  await expect(page.getByLabel(labels[0]!, { exact: true })).toBeVisible()
  await expect(appearance(page, labels[0]!)).rejects.toThrow(
    /Application stylesheet not applied: .*"readable":true,"rules":0,"failedRequests":null/,
  )
})

test('unfocused login input boundaries contrast with inside and outside surfaces', async ({
  page,
}) => {
  await page.goto('/')
  for (const label of labels) {
    await expect(page.getByLabel(label, { exact: true })).toBeVisible()
    const result = await appearance(page, label)
    console.log(
      `${label}: ${JSON.stringify(result)} exterior contrast=${contrast(result.sides[0]!.color, result.surfaces[0]!.rgb)}`,
    )
    assertBoundary(result)
  }
})

for (const mode of ['normal', 'forced'] as const) {
  test(`${mode} colors keyboard focus is visible on each login input`, async ({ page }) => {
    await page.emulateMedia({ forcedColors: mode === 'forced' ? 'active' : 'none' })
    await page.goto('/')
    expect(await page.evaluate(() => matchMedia('(forced-colors: active)').matches)).toBe(
      mode === 'forced',
    )
    for (const label of labels) {
      const before = await page.screenshot({ animations: 'disabled' })
      await page.keyboard.press('Tab')
      await assertPaintedKeyboardFocus(page, label, before)
    }
  })
}

test('runtime mutations expose outside contrast and unsupported backgrounds', async ({ page }) => {
  await page.goto('/')
  const input = page.getByLabel(labels[0]!, { exact: true })
  await input.evaluate((element) => {
    const panel = element.closest('.workshop-panel') as HTMLElement
    panel.style.setProperty(
      'background-color',
      getComputedStyle(element).borderTopColor,
      'important',
    )
  })
  const outsideFailure = await appearance(page, labels[0]!)
  expect(contrast(outsideFailure.sides[0]!.color, outsideFailure.inside)).toBeGreaterThanOrEqual(3)
  expect(() => assertBoundary(outsideFailure)).toThrow(/exterior contrast/)
  console.log(
    `outside negative: interior=${contrast(outsideFailure.sides[0]!.color, outsideFailure.inside)} exterior=${contrast(outsideFailure.sides[0]!.color, outsideFailure.surfaces[0]!.rgb)}`,
  )
  await input.evaluate((element) => {
    const panel = element.closest('.workshop-panel') as HTMLElement
    panel.style.setProperty('background-image', 'linear-gradient(black, white)', 'important')
  })
  await expect(appearance(page, labels[0]!)).rejects.toThrow('Unsupported background')
})

test('translucent ancestor backgrounds are composited over opaque ancestors', async ({ page }) => {
  await page.goto('/')
  await page.getByLabel(labels[0]!, { exact: true }).evaluate((element) => {
    const label = element.parentElement as HTMLElement
    const panel = element.closest('.workshop-panel') as HTMLElement
    panel.style.setProperty('background-color', 'rgb(255, 255, 255)', 'important')
    label.style.setProperty('padding', '4px', 'important')
    label.style.setProperty('background-color', 'rgba(0, 0, 0, 0.5)', 'important')
  })
  const result = await appearance(page, labels[0]!)
  expect(result.surfaces[0]!.rgb).toEqual([127.5, 127.5, 127.5])
  expect(() => assertBoundary(result)).toThrow(/exterior contrast/)
  console.log(`composited negative: ${JSON.stringify(result.surfaces[0])}`)
})

test('missing opaque surface reports the sampled geometry and ancestor layers', async ({
  page,
}) => {
  await page.setContent(`
    <style>
      html, body { margin: 0; width: 100%; height: 100%; background: transparent }
      div { position: absolute; left: 40px; top: 40px; width: 240px; height: 120px;
        background: rgba(20, 40, 60, 0.5) }
      input { position: absolute; left: 20px; top: 20px; width: 120px; height: 40px;
        box-sizing: border-box; border: 1px solid black; border-radius: 0; background: white;
        pointer-events: none }
    </style>
    <div><input aria-label="Synthetic input"></div>
  `)
  let message = ''
  try {
    await appearance(page, 'Synthetic input')
  } catch (error) {
    expect(error).toBeInstanceOf(Error)
    message = (error as Error).message
  }
  const marker = 'No opaque surrounding surface: '
  expect(message).toContain(marker)
  const details = JSON.parse(message.split(marker)[1]!.split('\n')[0]!)
  expect(details.side).toBe('Top')
  expect(details.point).toEqual({ x: 120.5, y: 59.5 })
  expect(details.inputBounds).toMatchObject({ left: 60, top: 60, right: 180, bottom: 100 })
  expect(details.hitTest).toEqual({ tagName: 'DIV', accepted: true })
  expect(details.alpha).toBe(0.5)
  expect(details.ancestors.map((ancestor: { tagName: string }) => ancestor.tagName)).toEqual([
    'DIV',
    'BODY',
    'HTML',
  ])
  expect(details.ancestors[0]).toMatchObject({
    bounds: { left: 40, top: 40, right: 280, bottom: 160 },
    containsPoint: true,
    backgroundColor: 'rgba(20, 40, 60, 0.5)',
    backgroundAlpha: 0.5,
    compositeAlpha: 0.5,
  })
  for (const ancestor of details.ancestors.slice(1)) {
    expect(ancestor.containsPoint).toBe(true)
    expect(ancestor.backgroundAlpha).toBe(0)
    expect(ancestor.compositeAlpha).toBe(0.5)
  }
})

test('one-pixel pointer-inert overlay at boundary is rejected', async ({ page }) => {
  await page.goto('/')
  await page.getByLabel(labels[0]!, { exact: true }).evaluate((element) => {
    const rect = element.getBoundingClientRect()
    const overlay = document.createElement('div')
    Object.assign(overlay.style, {
      position: 'fixed',
      left: `${rect.left}px`,
      top: `${Math.floor(rect.top) - 1}px`,
      width: `${rect.width}px`,
      height: '1px',
      background: getComputedStyle(element).borderTopColor,
      zIndex: '2147483647',
      pointerEvents: 'none',
    })
    document.body.appendChild(overlay)
  })
  await expect(appearance(page, labels[0]!)).rejects.toThrow('Outside pixel differs')
})

test('off-center one-pixel boundary overlay is rejected', async ({ page }) => {
  await page.goto('/')
  await page.getByLabel(labels[0]!, { exact: true }).evaluate((element) => {
    const rect = element.getBoundingClientRect()
    const overlay = document.createElement('div')
    Object.assign(overlay.style, {
      position: 'fixed',
      left: `${rect.left + 20}px`,
      top: `${Math.floor(rect.top) - 1}px`,
      width: '4px',
      height: '1px',
      background: getComputedStyle(element).borderTopColor,
      zIndex: '2147483647',
      pointerEvents: 'none',
    })
    document.body.appendChild(overlay)
  })
  await expect(appearance(page, labels[0]!)).rejects.toThrow('Outside pixel differs')
})

test('translucent keyboard focus is checked against its rendered color', async ({ page }) => {
  await page.goto('/')
  await page.addStyleTag({
    content:
      'input:focus-visible { border-color: rgba(5, 0, 73, 0.8) !important; outline: 2px solid rgba(5, 0, 73, 0.8) !important; outline-offset: 0 !important }',
  })
  const before = await page.screenshot({ animations: 'disabled' })
  await page.keyboard.press('Tab')
  const result = await appearance(page, labels[0]!)
  expect(result.outline.color[3]).toBe(0.8)
  await assertPaintedKeyboardFocus(page, labels[0]!, before)
})

test('translucent unfocused borders remain unsupported', async ({ page }) => {
  await page.goto('/')
  await page.getByLabel(labels[0]!, { exact: true }).evaluate((element) => {
    ;(element as HTMLElement).style.setProperty('border-color', 'rgba(5, 0, 73, 0.8)', 'important')
  })
  await expect(appearance(page, labels[0]!)).rejects.toThrow('Unsupported non-opaque border')
})

test('an obscured outline cannot be substituted by a matching visible border', async ({ page }) => {
  await page.goto('/')
  await page.addStyleTag({
    content:
      'input:focus-visible { border: 2px solid rgba(5, 0, 73, 0.8) !important; outline: 2px solid rgba(5, 0, 73, 0.8) !important; outline-offset: 0 !important }',
  })
  const before = await page.screenshot({ animations: 'disabled' })
  await page.keyboard.press('Tab')
  const input = page.getByLabel(labels[0]!, { exact: true })
  const result = await appearance(page, labels[0]!)
  expect(result.focused).toBe(true)
  expect(result.focusVisible).toBe(true)
  expect(result.outline.color).toEqual([5, 0, 73, 0.8])
  assertKeyboardFocus(result)
  await input.evaluate((element) => {
    const r = element.getBoundingClientRect()
    const rectangles = [
      [r.left - 8, r.top - 8, r.width + 16, 8],
      [r.right, r.top, 8, r.height],
      [r.left - 8, r.bottom, r.width + 16, 8],
      [r.left - 8, r.top, 8, r.height],
    ]
    for (const [left, top, width, height] of rectangles) {
      const cover = document.createElement('div')
      Object.assign(cover.style, {
        position: 'fixed',
        left: `${left}px`,
        top: `${top}px`,
        width: `${width}px`,
        height: `${height}px`,
        background: 'white',
        zIndex: '2147483647',
        pointerEvents: 'none',
      })
      document.body.appendChild(cover)
    }
  })
  const screenshot = await page.screenshot({ animations: 'disabled' })
  const pixels = await input.evaluate(async (element, bytes) => {
    const image = await createImageBitmap(
      new Blob([Uint8Array.from(atob(bytes), (c) => c.charCodeAt(0))], { type: 'image/png' }),
    )
    const canvas = document.createElement('canvas')
    canvas.width = image.width
    canvas.height = image.height
    const context = canvas.getContext('2d')!
    context.drawImage(image, 0, 0)
    const r = element.getBoundingClientRect()
    const x = Math.floor((r.left + r.right) / 2)
    const sample = (y: number) => Array.from(context.getImageData(x, y, 1, 1).data).slice(0, 3)
    return {
      outside: sample(Math.floor(r.top) - 2),
      border: sample(Math.floor(r.top) + 1),
      bounds: r.toJSON(),
    }
  }, screenshot.toString('base64'))
  console.log('occlusion pixels', JSON.stringify(pixels))
  expect(pixels.outside).toEqual([255, 255, 255])
  expect(pixels.border).toEqual([55, 51, 109])
  await expect(assertPaintedKeyboardFocus(page, labels[0]!, before)).rejects.toThrow(
    /painted focus outline/,
  )
})

test('low contrast translucent focus is rejected', async ({ page }) => {
  await page.goto('/')
  await page.addStyleTag({
    content: 'input:focus-visible { outline: 2px solid rgba(5, 0, 73, 0.1) !important }',
  })
  await page.keyboard.press('Tab')
  const result = await appearance(page, labels[0]!)
  expect(result.focused).toBe(true)
  expect(result.focusVisible).toBe(true)
  expect(result.outline.style).toBe('solid')
  expect(result.outline.width).toBe(2)
  expect(result.outline.color).toEqual([5, 0, 73, 0.1])
  expect(result.inside).toEqual([255, 255, 255])
  for (const surface of result.surfaces) expect(surface.rgb).toEqual([255, 255, 255])
  // Independently calculated alpha composite of rgba(5,0,73,.1) on white.
  const rendered = result.outline.color.slice(0, 3).map((channel) => channel * 0.1 + 255 * 0.9)
  expect(rendered).toEqual([230, 229.5, 236.8])
  const screenshot = await page.screenshot({ animations: 'disabled' })
  const pixel = await page
    .getByLabel(labels[0]!, { exact: true })
    .evaluate(async (element, bytes) => {
      const image = await createImageBitmap(
        new Blob([Uint8Array.from(atob(bytes), (c) => c.charCodeAt(0))], { type: 'image/png' }),
      )
      const canvas = document.createElement('canvas')
      canvas.width = image.width
      canvas.height = image.height
      const context = canvas.getContext('2d')!
      context.drawImage(image, 0, 0)
      const rect = element.getBoundingClientRect()
      return Array.from(
        context.getImageData(
          Math.floor((rect.left + rect.right) / 2),
          Math.floor(rect.top) - 1,
          1,
          1,
        ).data,
      ).slice(0, 3)
    }, screenshot.toString('base64'))
  pixel.forEach((channel, index) =>
    expect(Math.abs(channel - rendered[index]!)).toBeLessThanOrEqual(2),
  )
  expect(contrast([230, 229.5, 236.8], [255, 255, 255])).toBeCloseTo(1.2464, 4)
  expect(() => assertKeyboardFocus(result)).toThrow(/focus outline contrast/)
})

test('translucent focus with differing adjacent colors fails closed', async ({ page }) => {
  await page.goto('/')
  await page.getByLabel(labels[0]!, { exact: true }).evaluate((element) => {
    ;(element.closest('.workshop-panel') as HTMLElement).style.setProperty(
      'background-color',
      'rgb(240, 240, 240)',
      'important',
    )
  })
  await page.addStyleTag({
    content: 'input:focus-visible { outline: 2px solid rgba(5, 0, 73, 0.8) !important }',
  })
  await page.keyboard.press('Tab')
  const result = await appearance(page, labels[0]!)
  expect(() => assertKeyboardFocus(result)).toThrow(
    'Unsupported translucent focus with differing adjacent surfaces',
  )
})

test('forced-colors focus occlusion is rejected', async ({ page }) => {
  await page.emulateMedia({ forcedColors: 'active' })
  await page.goto('/')
  const before = await page.screenshot({ animations: 'disabled' })
  await page.keyboard.press('Tab')
  await page.getByLabel(labels[0]!, { exact: true }).evaluate((element) => {
    const rect = element.getBoundingClientRect()
    const cover = document.createElement('div')
    Object.assign(cover.style, {
      position: 'fixed',
      left: `${rect.left - 5}px`,
      top: `${rect.top - 5}px`,
      width: `${rect.width + 10}px`,
      height: `${rect.height + 10}px`,
      background: 'Canvas',
      zIndex: '2147483647',
      pointerEvents: 'none',
    })
    document.body.appendChild(cover)
  })
  await expect(assertPaintedKeyboardFocus(page, labels[0]!, before)).rejects.toThrow(
    /painted focus outline/,
  )
})

test('forced colors keyboard focus regression detects removed outline', async ({ page }) => {
  await page.emulateMedia({ forcedColors: 'active' })
  await page.goto('/')
  await page.addStyleTag({ content: 'input:focus-visible { outline: none !important }' })
  await page.keyboard.press('Tab')
  const result = await appearance(page, labels[0]!)
  expect(result.focused).toBe(true)
  expect(() => assertKeyboardFocus(result)).toThrow()
  console.log(`focus negative: ${JSON.stringify(result.outline)}`)
})

test('a pointer-inert cover hiding the entire input border is rejected', async ({ page }) => {
  await page.goto('/')
  await page.getByLabel(labels[0]!, { exact: true }).evaluate((element) => {
    const rect = element.getBoundingClientRect()
    const cover = document.createElement('div')
    Object.assign(cover.style, {
      position: 'fixed',
      left: `${rect.left}px`,
      top: `${rect.top}px`,
      width: `${rect.width}px`,
      height: `${rect.height}px`,
      background: 'white',
      zIndex: '2147483647',
      pointerEvents: 'none',
    })
    document.body.appendChild(cover)
  })
  await expect(appearance(page, labels[0]!)).rejects.toThrow(/painted border/)
})

test('a black pointer-inert cover hiding the entire input border is rejected', async ({ page }) => {
  await page.goto('/')
  await page.getByLabel(labels[0]!, { exact: true }).evaluate((element) => {
    const rect = element.getBoundingClientRect()
    const cover = document.createElement('div')
    Object.assign(cover.style, {
      position: 'fixed',
      left: `${rect.left}px`,
      top: `${rect.top}px`,
      width: `${rect.width}px`,
      height: `${rect.height}px`,
      background: 'black',
      zIndex: '2147483647',
      pointerEvents: 'none',
    })
    cover.id = 'black-border-cover'
    document.body.appendChild(cover)
  })
  const cover = page.locator('#black-border-cover')
  await expect(cover).toBeVisible()
  await expect(cover).toHaveCSS('background-color', 'rgb(0, 0, 0)')
  await expect(cover).toHaveCSS('opacity', '1')
  await expect(cover).toHaveCSS('pointer-events', 'none')
  await expect(appearance(page, labels[0]!)).rejects.toThrow(/painted border/)
})

test('normal-colors keyboard focus regression detects removed outline', async ({ page }) => {
  await page.goto('/')
  await page.addStyleTag({ content: 'input:focus-visible { outline: none !important }' })
  const before = await page.screenshot({ animations: 'disabled' })
  await page.keyboard.press('Tab')
  const result = await appearance(page, labels[0]!)
  expect(result.focused).toBe(true)
  expect(result.focusVisible).toBe(true)
  expect(result.outline.style).toBe('none')
  expect(() => assertKeyboardFocus(result)).toThrow()
  await expect(assertPaintedKeyboardFocus(page, labels[0]!, before)).rejects.toThrow()
})

test('partially obscured keyboard focus is rejected', async ({ page }) => {
  await page.goto('/')
  await page.getByLabel(labels[0]!, { exact: true }).evaluate((element) => {
    const rect = element.getBoundingClientRect()
    const cover = document.createElement('div')
    Object.assign(cover.style, {
      position: 'fixed',
      left: `${rect.left + rect.width / 2}px`,
      top: `${rect.top - 8}px`,
      width: `${rect.width / 2 + 8}px`,
      height: `${rect.height + 16}px`,
      background: 'white',
      zIndex: '2147483647',
      pointerEvents: 'none',
    })
    document.body.appendChild(cover)
  })
  const before = await page.screenshot({ animations: 'disabled' })
  await page.keyboard.press('Tab')
  await expect(assertPaintedKeyboardFocus(page, labels[0]!, before)).rejects.toThrow(
    /painted focus/,
  )
})
