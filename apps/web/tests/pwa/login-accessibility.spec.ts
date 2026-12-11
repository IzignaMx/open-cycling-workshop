import { expect, test } from '@playwright/test'
import {
  labels,
  contrast,
  appearance,
  assertBoundary,
  assertKeyboardFocus,
  assertPaintedKeyboardFocus,
} from './login-appearance'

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
