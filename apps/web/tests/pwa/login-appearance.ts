import { expect, type Page } from '@playwright/test'

// Chromium/DPR-1 regression checks for the built login in this fixture only.
// Sampling excludes rounded corners and allows small gaps; it is not a paint
// model, a focus-area calculation, a cross-browser/device check, or an audit of
// WCAG conformance. Unsupported effects fail closed in appearance().
export const labels = ['Organización', 'Usuario', 'Contraseña']

// A page whose application stylesheet request failed still fires `load` and
// renders unstyled, so every surface looks transparent and a contrast check
// reports a missing surface instead of the failed request. appearance() names
// that condition before it measures anything and lists the requests the browser
// saw fail, which is a test-environment fault and not a contrast result.
const failedRequests = new WeakMap<Page, { url: string; failure: string }[]>()

export function trackFailedRequests(page: Page) {
  const failures: { url: string; failure: string }[] = []
  failedRequests.set(page, failures)
  page.on('requestfailed', (request) =>
    failures.push({
      url: new URL(request.url()).pathname,
      failure: request.failure()?.errorText ?? 'unknown',
    }),
  )
}

async function assertApplicationStyled(page: Page) {
  // Synthetic pages built with setContent() have no application root to check.
  if ((await page.locator('#root').count()) === 0) return
  const state = await page.evaluate(() => {
    const sheet = [...document.styleSheets].find((candidate) =>
      candidate.href?.includes('/assets/'),
    )
    let readable = true
    let rules = 0
    try {
      rules = sheet?.cssRules.length ?? 0
    } catch {
      // The browser lists a stylesheet whose request failed but hides its rules.
      readable = false
    }
    return { sheetFound: sheet !== undefined, readable, rules }
  })
  if (!state.sheetFound || !state.readable || state.rules === 0)
    throw new Error(
      `Application stylesheet not applied: ${JSON.stringify({
        ...state,
        failedRequests: failedRequests.get(page) ?? [],
      })}`,
    )
}

type RGB = [number, number, number]

export function contrast(a: RGB, b: RGB) {
  const luminance = (color: RGB) => {
    const [r, g, b] = color.map((channel) => {
      const value = channel / 255
      return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4
    })
    return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!
  }
  const [x, y] = [luminance(a), luminance(b)]
  return (Math.max(x!, y!) + 0.05) / (Math.min(x!, y!) + 0.05)
}

export async function appearance(page: Page, label: string) {
  await assertApplicationStyled(page)
  const result = await page.getByLabel(label, { exact: true }).evaluate((element) => {
    type Color = [number, number, number, number]
    function color(value: string): Color {
      const match = value.match(
        /^rgba?\(\s*([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\s*\)$/,
      )
      if (match)
        return [Number(match[1]), Number(match[2]), Number(match[3]), Number(match[4] ?? 1)]
      // Accept only explicitly opaque oklch values here; other CSS Color 4
      // forms require an explicit, precision-preserving conversion first.
      if (
        !/^oklch\(\s*[\d.]+%?\s+[\d.]+%?\s+[-\d.]+(?:deg)?\s*\)$/.test(value) ||
        !CSS.supports('color', value)
      ) {
        throw new Error(`Unsupported computed color: ${value}`)
      }
      const context = document.createElement('canvas').getContext('2d')
      if (!context) throw new Error('No color conversion canvas')
      context.clearRect(0, 0, 1, 1)
      context.fillStyle = value
      context.fillRect(0, 0, 1, 1)
      const [r, g, b, a] = context.getImageData(0, 0, 1, 1).data
      if (a !== 255) throw new Error(`Unsupported translucent computed color: ${value}`)
      return [r!, g!, b!, 1]
    }
    function supported(style: CSSStyleDeclaration) {
      if (
        style.backgroundImage !== 'none' ||
        style.opacity !== '1' ||
        style.filter !== 'none' ||
        style.backdropFilter !== 'none' ||
        style.mixBlendMode !== 'normal' ||
        style.transform !== 'none' ||
        style.clipPath !== 'none' ||
        style.maskImage !== 'none' ||
        style.boxShadow.includes('inset')
      )
        throw new Error('Unsupported background, opacity, effect, transform or shadow')
    }
    const style = getComputedStyle(element)
    supported(style)
    const inside = color(style.backgroundColor)
    if (inside[3] !== 1 || style.backgroundClip !== 'border-box') {
      throw new Error('Unsupported input background or background clip')
    }
    const rect = element.getBoundingClientRect()
    const radii = [
      style.borderTopLeftRadius,
      style.borderTopRightRadius,
      style.borderBottomRightRadius,
      style.borderBottomLeftRadius,
    ]
    if (radii.some((radius) => !/^\d+(?:\.\d+)?px$/.test(radius)))
      throw new Error('Unsupported border radius')
    const inset = Math.ceil(Math.max(...radii.map(parseFloat))) + 2
    if (rect.width <= inset * 2 || rect.height <= inset * 2)
      throw new Error('No straight boundary span')
    const bounds = { left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom, inset }
    if (window.devicePixelRatio !== 1) throw new Error('Unsupported device pixel ratio')
    // Centers of the first complete screen pixels outside each boundary.
    const points = [
      [Math.floor(rect.left + rect.width / 2) + 0.5, Math.floor(rect.top) - 0.5],
      [Math.ceil(rect.right) + 0.5, Math.floor(rect.top + rect.height / 2) + 0.5],
      [Math.floor(rect.left + rect.width / 2) + 0.5, Math.ceil(rect.bottom) + 0.5],
      [Math.floor(rect.left) - 0.5, Math.floor(rect.top + rect.height / 2) + 0.5],
    ]
    const ancestors: Element[] = []
    for (let node = element.parentElement; node; node = node.parentElement) {
      ancestors.push(node)
      supported(getComputedStyle(node))
    }
    const surfaces = points.map(([x, y], side) => {
      const hit = document.elementFromPoint(x!, y!)
      if (!hit || (hit !== element && !ancestors.includes(hit)))
        throw new Error(`Outside boundary obscured or offscreen: ${hit?.tagName}`)
      let alpha = 0
      const rgb = [0, 0, 0]
      const layers: string[] = []
      const considered: {
        tagName: string
        bounds: { left: number; top: number; right: number; bottom: number }
        containsPoint: boolean
        backgroundColor: string
        backgroundAlpha: number | null
        compositeAlpha: number
      }[] = []
      for (const node of ancestors) {
        const bounds = node.getBoundingClientRect()
        const ancestor = getComputedStyle(node)
        supported(ancestor)
        const containsPoint = !(
          x! <= bounds.left ||
          x! >= bounds.right ||
          y! <= bounds.top ||
          y! >= bounds.bottom
        )
        const entry = {
          tagName: node.tagName,
          bounds: {
            left: bounds.left,
            top: bounds.top,
            right: bounds.right,
            bottom: bounds.bottom,
          },
          containsPoint,
          backgroundColor: ancestor.backgroundColor,
          backgroundAlpha: null as number | null,
          compositeAlpha: alpha,
        }
        considered.push(entry)
        if (!containsPoint) {
          if (ancestor.overflowX !== 'visible' || ancestor.overflowY !== 'visible')
            throw new Error('Unsupported clipping')
          continue
        }
        const widths = [
          ancestor.borderTopWidth,
          ancestor.borderRightWidth,
          ancestor.borderBottomWidth,
          ancestor.borderLeftWidth,
        ].map(parseFloat)
        if (
          y! < bounds.top + widths[0]! ||
          x! > bounds.right - widths[1]! ||
          y! > bounds.bottom - widths[2]! ||
          x! < bounds.left + widths[3]!
        )
          throw new Error('Unsupported ancestor border at outside point')
        const bg = color(ancestor.backgroundColor)
        layers.push(`${node.tagName}: ${ancestor.backgroundColor}`)
        for (let i = 0; i < 3; i++) rgb[i] = rgb[i]! + (1 - alpha) * bg[3] * bg[i]!
        alpha += (1 - alpha) * bg[3]
        entry.backgroundAlpha = bg[3]
        entry.compositeAlpha = alpha
        if (alpha >= 1 - 1e-10) break
      }
      if (alpha < 1 - 1e-10)
        throw new Error(
          `No opaque surrounding surface: ${JSON.stringify({
            side: ['Top', 'Right', 'Bottom', 'Left'][side],
            point: { x, y },
            inputBounds: bounds,
            hitTest: { tagName: hit.tagName, accepted: true },
            alpha,
            ancestors: considered,
          })}`,
        )
      return { rgb: rgb as [number, number, number], layers }
    })
    const sides = (['Top', 'Right', 'Bottom', 'Left'] as const).map((side) => {
      const border = color(style[`border${side}Color`])
      // Focus checks measure the outline, not the focused input border. The
      // unfocused boundary check still requires an opaque border on every side.
      if (border[3] !== 1 && element !== document.activeElement)
        throw new Error('Unsupported non-opaque border')
      return {
        side,
        color: border.slice(0, 3) as [number, number, number],
        style: style[`border${side}Style`],
        width: parseFloat(style[`border${side}Width`]),
      }
    })
    return {
      inside: inside.slice(0, 3) as [number, number, number],
      surfaces,
      bounds,
      points,
      sides,
      focused: element === document.activeElement,
      focusVisible: element.matches(':focus-visible'),
      outline: {
        color: color(style.outlineColor),
        style: style.outlineStyle,
        width: parseFloat(style.outlineWidth),
      },
    }
  })
  // Verify computed composition against the actual rendered outside pixels;
  // this catches pointer-inert overlays and other paint missed by hit testing.
  // A focused outline occupies those pixels, so this comparison applies only
  // to the unfocused boundary test and its negative controls.
  if (!result.focused) {
    const screenshot = await page.screenshot({ animations: 'disabled' })
    await page.evaluate(
      async ({ bytes, bounds, surfaces, inside, sides }) => {
        const binary = atob(bytes)
        const data = Uint8Array.from(binary, (character) => character.charCodeAt(0))
        const bitmap = await createImageBitmap(new Blob([data], { type: 'image/png' }))
        const canvas = document.createElement('canvas')
        canvas.width = bitmap.width
        canvas.height = bitmap.height
        const context = canvas.getContext('2d')
        if (!context) throw new Error('No screenshot canvas')
        context.drawImage(bitmap, 0, 0)
        const image = context.getImageData(0, 0, canvas.width, canvas.height)
        function check(x: number, y: number, side: number) {
          if (x < 0 || y < 0 || x >= bitmap.width || y >= bitmap.height)
            throw new Error('Outside pixel offscreen')
          const offset = (y * bitmap.width + x) * 4
          const actual = Array.from(image.data.slice(offset, offset + 3))
          const expected = surfaces[side]!.rgb
          if (actual.some((channel, i) => Math.abs(channel - expected[i]!) > 1)) {
            throw new Error(
              `Outside pixel differs from computed surface: side ${side}, ${x},${y}: ${actual} vs ${expected}`,
            )
          }
        }
        for (
          let x = Math.ceil(bounds.left + bounds.inset);
          x < Math.floor(bounds.right - bounds.inset);
          x++
        ) {
          check(x, Math.floor(bounds.top) - 1, 0)
          check(x, Math.ceil(bounds.bottom), 2)
        }
        for (
          let y = Math.ceil(bounds.top + bounds.inset);
          y < Math.floor(bounds.bottom - bounds.inset);
          y++
        ) {
          check(Math.ceil(bounds.right), y, 1)
          check(Math.floor(bounds.left) - 1, y, 3)
        }
        // For these opaque solid inputs, a straight-edge pixel must approximate
        // a border/fill RGB blend, not merely be darker than the fill. Allow
        // three channel levels for screenshot rounding and require at least 30%
        // border contribution across 90% of each span. Lookalike paint can
        // still satisfy this bounded check; it is not a general paint model.
        function painted(points: number[][], side: number) {
          let hits = 0
          const delta = sides[side]!.color.map((c, i) => c - inside[i]!)
          const squaredLength = delta.reduce((sum, value) => sum + value * value, 0)
          for (const [x, y, dx, dy] of points) {
            const visible = [0, 1].some((step) => {
              const px = x! + dx! * step
              const py = y! + dy! * step
              if (px < 0 || py < 0 || px >= bitmap.width || py >= bitmap.height)
                throw new Error('Border pixel offscreen')
              if (!squaredLength) return false
              const offset = (py * bitmap.width + px) * 4
              const actual = inside.map((_, i) => image.data[offset + i]!)
              const fraction =
                delta.reduce((sum, value, i) => sum + (actual[i]! - inside[i]!) * value, 0) /
                squaredLength
              if (fraction < 0.3) return false
              const boundedFraction = Math.min(1, fraction)
              return actual.every(
                (channel, i) => Math.abs(channel - (inside[i]! + boundedFraction * delta[i]!)) <= 3,
              )
            })
            if (visible) hits++
          }
          if (!points.length || hits / points.length < 0.9)
            throw new Error(`Missing painted border on side ${side}: ${hits}/${points.length}`)
        }
        const horizontal = Array.from(
          {
            length: Math.floor(bounds.right - bounds.inset) - Math.ceil(bounds.left + bounds.inset),
          },
          (_, i) => Math.ceil(bounds.left + bounds.inset) + i,
        )
        const vertical = Array.from(
          {
            length: Math.floor(bounds.bottom - bounds.inset) - Math.ceil(bounds.top + bounds.inset),
          },
          (_, i) => Math.ceil(bounds.top + bounds.inset) + i,
        )
        painted(
          horizontal.map((x) => [x, Math.floor(bounds.top), 0, 1]),
          0,
        )
        painted(
          vertical.map((y) => [Math.ceil(bounds.right) - 1, y, -1, 0]),
          1,
        )
        painted(
          horizontal.map((x) => [x, Math.ceil(bounds.bottom) - 1, 0, -1]),
          2,
        )
        painted(
          vertical.map((y) => [Math.floor(bounds.left), y, 1, 0]),
          3,
        )
      },
      {
        bytes: screenshot.toString('base64'),
        bounds: result.bounds,
        surfaces: result.surfaces,
        inside: result.inside,
        sides: result.sides,
      },
    )
  }
  return result
}

type Appearance = Awaited<ReturnType<typeof appearance>>
export function assertBoundary(result: Appearance) {
  expect(result.focused).toBe(false)
  for (const [index, side] of result.sides.entries()) {
    expect(side.style, `${side.side} border style`).toBe('solid')
    expect(side.width, `${side.side} border width`).toBeGreaterThan(0)
    expect(
      contrast(side.color, result.inside),
      `${side.side} interior contrast`,
    ).toBeGreaterThanOrEqual(3)
    expect(
      contrast(side.color, result.surfaces[index]!.rgb),
      `${side.side} exterior contrast`,
    ).toBeGreaterThanOrEqual(3)
  }
}

function renderedOutline(result: Appearance, surface: RGB): RGB {
  const [r, g, b, alpha] = result.outline.color
  // For a translucent outline our bounded pixel comparison assumes the same
  // opaque backdrop inside and outside the input; otherwise fail closed.
  if (alpha < 1 && result.inside.some((channel, i) => Math.abs(channel - surface[i]!) > 1))
    throw new Error('Unsupported translucent focus with differing adjacent surfaces')
  return [r, g, b].map((channel, i) => channel * alpha + surface[i]! * (1 - alpha)) as RGB
}

export function assertKeyboardFocus(result: Appearance) {
  expect(result.focused).toBe(true)
  expect(result.focusVisible).toBe(true)
  expect(['solid', 'auto']).toContain(result.outline.style)
  expect(result.outline.width).toBeGreaterThan(0)
  expect(result.outline.color[3]).toBeGreaterThan(0)
  expect(result.outline.color[3]).toBeLessThanOrEqual(1)
  for (const surface of result.surfaces) {
    expect(
      contrast(renderedOutline(result, surface.rgb), surface.rgb),
      'focus outline contrast',
    ).toBeGreaterThanOrEqual(3)
  }
}

export async function assertPaintedKeyboardFocus(page: Page, label: string, before: Buffer) {
  const result = await appearance(page, label)
  assertKeyboardFocus(result)
  const after = await page.screenshot({ animations: 'disabled' })
  // The browser's automatic outline can overlap the border pixels. Compare a
  // focused screenshot with the outline suppressed, keeping the border intact,
  // so an indistinguishable border is never accepted as proof of outline paint.
  const input = page.getByLabel(label, { exact: true })
  const originalStyle = await input.evaluate((element) => {
    const html = element as HTMLElement
    const original = html.getAttribute('style')
    const style = getComputedStyle(element)
    const border = [style.borderTop, style.borderRight, style.borderBottom, style.borderLeft]
    const rect = element.getBoundingClientRect().toJSON()
    html.style.setProperty('outline', 'none', 'important')
    const suppressed = getComputedStyle(element)
    if (
      suppressed.outlineStyle !== 'none' ||
      JSON.stringify(border) !==
        JSON.stringify([
          suppressed.borderTop,
          suppressed.borderRight,
          suppressed.borderBottom,
          suppressed.borderLeft,
        ]) ||
      JSON.stringify(rect) !== JSON.stringify(element.getBoundingClientRect().toJSON()) ||
      element !== document.activeElement ||
      !element.matches(':focus-visible')
    ) {
      if (original === null) element.removeAttribute('style')
      else element.setAttribute('style', original)
      throw new Error('Unsupported outline suppression: focus, geometry or border changed')
    }
    return original
  })
  let withoutOutline: Buffer
  try {
    withoutOutline = await page.screenshot({ animations: 'disabled' })
  } finally {
    await input.evaluate((element, original) => {
      if (original === null) element.removeAttribute('style')
      else element.setAttribute('style', original)
    }, originalStyle)
  }
  const matches = await page.getByLabel(label, { exact: true }).evaluate(
    async (element, data) => {
      async function pixels(base64: string) {
        const bytes = Uint8Array.from(atob(base64), (c) => c.charCodeAt(0))
        const image = await createImageBitmap(new Blob([bytes], { type: 'image/png' }))
        const canvas = document.createElement('canvas')
        canvas.width = image.width
        canvas.height = image.height
        const context = canvas.getContext('2d')
        if (!context) throw new Error('No screenshot canvas')
        context.drawImage(image, 0, 0)
        return context
      }
      const oldImage = await pixels(data.before)
      const newImage = await pixels(data.after)
      const noOutlineImage = await pixels(data.withoutOutline)
      const rect = element.getBoundingClientRect()
      const style = getComputedStyle(element)
      const inset =
        Math.ceil(
          Math.max(
            ...[
              style.borderTopLeftRadius,
              style.borderTopRightRadius,
              style.borderBottomRightRadius,
              style.borderBottomLeftRadius,
            ].map(parseFloat),
          ),
        ) + 2
      const horizontal = Array.from(
        { length: Math.floor(rect.right - inset) - Math.ceil(rect.left + inset) },
        (_, i) => Math.ceil(rect.left + inset) + i,
      )
      const vertical = Array.from(
        { length: Math.floor(rect.bottom - inset) - Math.ceil(rect.top + inset) },
        (_, i) => Math.ceil(rect.top + inset) + i,
      )
      const spans = [horizontal, vertical, horizontal, vertical]
      return spans.map((span, side) => {
        let hits = 0
        for (const position of span) {
          let found = false
          for (let d = -5; d <= 5; d++) {
            const [x, y] =
              side === 0
                ? [position, Math.floor(rect.top) + d]
                : side === 1
                  ? [Math.ceil(rect.right) - 1 + d, position]
                  : side === 2
                    ? [position, Math.ceil(rect.bottom) - 1 + d]
                    : [Math.floor(rect.left) + d, position]
            if (x! < 0 || y! < 0 || x! >= newImage.canvas.width || y! >= newImage.canvas.height)
              throw new Error('Focus sample offscreen')
            const oldPixel = oldImage.getImageData(x!, y!, 1, 1).data
            const newPixel = newImage.getImageData(x!, y!, 1, 1).data
            const noOutlinePixel = noOutlineImage.getImageData(x!, y!, 1, 1).data
            if (
              data.colors[side]!.every((channel, i) => Math.abs(newPixel[i]! - channel) <= 3) &&
              data.colors[side]!.some((channel, i) => Math.abs(oldPixel[i]! - channel) > 3) &&
              data.colors[side]!.some((channel, i) => Math.abs(noOutlinePixel[i]! - channel) > 3)
            )
              found = true
          }
          if (found) hits++
        }
        return { hits, total: span.length }
      })
    },
    {
      before: before.toString('base64'),
      after: after.toString('base64'),
      withoutOutline: withoutOutline.toString('base64'),
      colors: result.surfaces.map((surface) => renderedOutline(result, surface.rgb)),
    },
  )
  // A changed pixel somewhere is not enough: require an outline-colored,
  // newly painted pixel along 80% of each straight side. This is a bounded
  // regression check for these inputs, not a general focus or WCAG audit.
  for (const [side, span] of matches.entries()) {
    expect(span.total, `${label} painted focus span ${side}`).toBeGreaterThan(0)
    expect(
      span.hits / span.total,
      `${label} painted focus outline side ${side}`,
    ).toBeGreaterThanOrEqual(0.8)
  }
}
