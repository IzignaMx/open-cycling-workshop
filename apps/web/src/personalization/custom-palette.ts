/** Closed, RGB-only candidate palette. Not a stored branding profile. */
export const CUSTOM_SWATCHES = ['primary', 'secondary', 'highlight', 'trim'] as const
export type Swatch = (typeof CUSTOM_SWATCHES)[number]
export type CustomSwatches = Record<Swatch, string>

export function parseCustomSwatches(value: unknown): CustomSwatches | null {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return null
  const record = value as Record<string, unknown>
  if (
    Reflect.ownKeys(record).length !== CUSTOM_SWATCHES.length ||
    !CUSTOM_SWATCHES.every((key) => Object.hasOwn(record, key))
  )
    return null
  const normalized = {} as CustomSwatches
  for (const key of CUSTOM_SWATCHES) {
    const color = record[key]
    if (typeof color !== 'string' || color.length !== 7 || !/^#[0-9a-f]{6}$/i.test(color))
      return null
    normalized[key] = color.toUpperCase()
  }
  return normalized
}

const BLACK = '#000000'
const WHITE = '#FFFFFF'
function rgb(hex: string) {
  return [1, 3, 5].map((offset) => Number.parseInt(hex.slice(offset, offset + 2), 16))
}
function luminance(hex: string) {
  const [r, g, b] = rgb(hex).map((byte) => {
    const value = byte / 255
    return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4
  })
  return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!
}
function contrast(a: string, b: string) {
  const first = luminance(a),
    second = luminance(b)
  return (Math.max(first, second) + 0.05) / (Math.min(first, second) + 0.05)
}
function ink(color: string) {
  return contrast(color, BLACK) >= contrast(color, WHITE) ? BLACK : WHITE
}
function blend(color: string, target: string, percent: number) {
  const end = rgb(target)
  return (
    '#' +
    rgb(color)
      .map((byte, index) =>
        Math.round((byte * (100 - percent) + end[index]! * percent) / 100)
          .toString(16)
          .padStart(2, '0'),
      )
      .join('')
      .toUpperCase()
  )
}

/** First quantized blend meeting the threshold on both admitted neutral surfaces. */
function distinguish(
  color: string,
  toward: string,
  surfaces: readonly string[],
  threshold: number,
) {
  for (let amount = 0; amount <= 100; amount++) {
    const candidate = blend(color, toward, amount)
    if (surfaces.every((surface) => contrast(candidate, surface) >= threshold)) return candidate
  }
  // Called only with the existing controlled theme neutrals. Do not render an
  // inaccessible candidate if a future neutral theme violates that precondition.
  return null
}

export function deriveCustomAccent(
  colors: CustomSwatches,
  scheme: 'light' | 'dark',
  surface: string,
  canvas: string,
) {
  const toward = scheme === 'light' ? BLACK : WHITE
  const surfaces = [surface, canvas]
  const accent = distinguish(colors.secondary, toward, surfaces, 3)
  const accentText = distinguish(colors.secondary, toward, surfaces, 4.5)
  if (!accent || !accentText) return null
  const accentHover = distinguish(blend(accent, toward, 12), toward, surfaces, 3)
  if (!accentHover) return null
  return {
    nav: colors.primary,
    navInk: ink(colors.primary),
    accent,
    accentInk: ink(accent),
    accentHover,
    accentHoverInk: ink(accentHover),
    accentText,
    highlight: colors.highlight,
    highlightInk: ink(colors.highlight),
    trim: colors.trim,
    trimInk: ink(colors.trim),
  }
}
