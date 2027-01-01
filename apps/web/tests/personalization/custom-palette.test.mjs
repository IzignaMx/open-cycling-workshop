import test from 'node:test'
import assert from 'node:assert/strict'
import * as catalog from '../../.tmp-personalization/src/personalization/catalog.js'

const example = { primary: '#234567', secondary: '#AC3489', highlight: '#F8C530', trim: '#5EF1BC' }
const preview = (swatches, theme = 'ritmo', scheme = 'light') => {
  assert.equal(typeof catalog.previewCustomPalette, 'function', 'custom palette preview is missing')
  return catalog.previewCustomPalette(swatches, theme, scheme)
}
const luminance = (hex) => {
  const channels = [1, 3, 5].map((index) => Number.parseInt(hex.slice(index, index + 2), 16) / 255)
  return channels.reduce(
    (sum, value, i) =>
      sum +
      [0.2126, 0.7152, 0.0722][i] *
        (value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4),
    0,
  )
}
const ratio = (a, b) => {
  const x = luminance(a),
    y = luminance(b)
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05)
}

test('custom preview preserves exact swatches, canonicalizes case and keeps independent semantic tokens', () => {
  const p = preview({ ...example, primary: '#abcdef' })
  assert.deepEqual(p.swatches, { ...example, primary: '#ABCDEF' })
  assert.equal(p.tokens.nav, '#ABCDEF')
  assert.deepEqual(p.tokens.semantic, catalog.SEMANTIC_TOKENS)
  assert.equal(p.tokens.highlight, example.highlight)
  assert.equal(p.tokens.trim, example.trim)
  assert.equal(catalog.PALETTES.length, 12)
})

test('non-RGB or non-closed swatch sets are rejected instead of reaching style values', () => {
  for (const bad of [
    null,
    [],
    {},
    { ...example, primary: '#123' },
    { ...example, trim: 'red' },
    { ...example, primary: '#123456\n' },
    { ...example, secondary: 'url(https://test.invalid)' },
    { ...example, highlight: '#12345678' },
    { ...example, primary: 123456 },
    { ...example, extra: '#123456' },
    { primary: '#123456' },
  ])
    assert.equal(preview(bad), null)
})

test('derived text, controls, hover and swatch labels stay readable across themes and extremes', () => {
  const colors = [
    '#000000',
    '#FFFFFF',
    '#777777',
    '#FF0000',
    '#00FF00',
    '#0000FF',
    '#FFFF00',
    '#00FFFF',
    '#FF00FF',
  ]
  for (const theme of catalog.THEMES)
    for (const scheme of ['light', 'dark'])
      for (let i = 0; i < colors.length; i++) {
        const swatches = {
          primary: colors[i],
          secondary: colors[(i + 2) % colors.length],
          highlight: colors[(i + 4) % colors.length],
          trim: colors[(i + 6) % colors.length],
        }
        const { tokens: t } = preview(swatches, theme.id, scheme)
        for (const [foreground, background] of [
          [t.navInk, t.nav],
          [t.accentInk, t.accent],
          [t.accentHoverInk, t.accentHover],
          [t.accentText, t.surface],
          [t.accentText, t.canvas],
          [t.highlightInk, t.highlight],
          [t.trimInk, t.trim],
        ])
          assert.ok(
            ratio(foreground, background) >= 4.5,
            `${theme.id}/${scheme}: ${foreground} on ${background}`,
          )
        for (const c of [t.accent, t.accentHover])
          for (const background of [t.surface, t.canvas]) assert.ok(ratio(c, background) >= 3)
      }
})

test('preview results are deterministic and unchanged preset tokens are retained', () => {
  const before = catalog.presentationTokens({
    themeId: 'ritmo',
    scheme: 'dark',
    paletteId: 'malva',
  })
  assert.deepEqual(preview(example, 'ritmo', 'dark'), preview(example, 'ritmo', 'dark'))
  assert.deepEqual(
    catalog.presentationTokens({ themeId: 'ritmo', scheme: 'dark', paletteId: 'malva' }),
    before,
  )
  assert.equal(preview(example, 'ritmo', 'dark').tokens.canvas, before.canvas)
})

test('the real preview is a closed disclosure with named controls, two schemes and no submit form', async () => {
  const { createElement } = await import('react')
  const { renderToStaticMarkup } = await import('react-dom/server')
  const { CustomPalettePreview } =
    await import('../../.tmp-personalization/src/features/branding/CustomPalettePreview.js')
  const html = renderToStaticMarkup(createElement(CustomPalettePreview))
  assert.match(html, /<details class="custom-palette-preview">/)
  assert.match(html, /Probar colores personalizados/)
  assert.match(html, /Laboratorio visual sin guardar/)
  assert.match(html, /aria-label="Vista clara"/)
  assert.match(html, /aria-label="Vista oscura"/)
  assert.equal((html.match(/<input /g) ?? []).length, 4)
  assert.match(html, /<button type="button">Restablecer colores de prueba/)
  assert.doesNotMatch(html, /<form|type="submit"/)
})
