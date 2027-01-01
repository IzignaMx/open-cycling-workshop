import type { PresentationPreferences } from './preferences.js'
import { deriveCustomAccent, parseCustomSwatches } from './custom-palette.js'

// Derived from the four approved visual proposals; appearance extensions are measured separately.
export const THEMES = [
  {
    id: 'banco',
    label: 'Banco de trabajo',
    defaultAppearance: 'light',
    recommendedPaletteId: 'bosque',
    recommendedPalettes: ['bosque', 'arcilla', 'tinta'],
    layout: {
      navigation: 'sidebar',
      orders: 'priority-list',
      metrics: 'metrics-band',
      support: 'split-support',
    },
    tokens: {
      canvas: '#F4F1E9',
      surface: '#FFFEFA',
      text: '#21372F',
      muted: '#56645B',
      borderDecorative: '#C9D0C7',
      borderControl: '#65776E',
      navSurface: '#203D31',
      navText: '#F9F9F1',
      radiusPanel: 12,
      radiusControl: 10,
    },
    appearances: {
      light: {
        canvas: '#F4F1E9',
        surface: '#FFFEFA',
        text: '#21372F',
        muted: '#56645B',
        borderDecorative: '#C9D0C7',
        borderControl: '#65776E',
        navSurface: '#203D31',
        navText: '#F9F9F1',
      },
      dark: {
        canvas: '#14221A',
        surface: '#1D2D24',
        text: '#F2F6F4',
        muted: '#B3C2C5',
        borderDecorative: '#52666F',
        borderControl: '#81989F',
        navSurface: '#101C16',
        navText: '#F2F6F4',
      },
    },
  },
  {
    id: 'plano',
    label: 'Plano técnico',
    defaultAppearance: 'light',
    recommendedPaletteId: 'cobalto',
    recommendedPalettes: ['cobalto', 'petroleo', 'indigo'],
    layout: {
      navigation: 'topbar',
      orders: 'comparison-list',
      metrics: 'metrics-band',
      support: 'split-support',
    },
    tokens: {
      canvas: '#EEF3F7',
      surface: '#FFFFFF',
      text: '#152D43',
      muted: '#4E6071',
      borderDecorative: '#C0CDD8',
      borderControl: '#687B8C',
      navSurface: '#FFFFFF',
      navText: '#152D43',
      radiusPanel: 4,
      radiusControl: 4,
    },
    appearances: {
      light: {
        canvas: '#EEF3F7',
        surface: '#FFFFFF',
        text: '#152D43',
        muted: '#4E6071',
        borderDecorative: '#C0CDD8',
        borderControl: '#687B8C',
        navSurface: '#FFFFFF',
        navText: '#152D43',
      },
      dark: {
        canvas: '#111D28',
        surface: '#1B2B39',
        text: '#F0F5FA',
        muted: '#B6C6D4',
        borderDecorative: '#50677A',
        borderControl: '#819EB4',
        navSurface: '#132231',
        navText: '#F0F5FA',
      },
    },
  },
  {
    id: 'ritmo',
    label: 'Ritmo modular',
    defaultAppearance: 'light',
    recommendedPaletteId: 'malva',
    recommendedPalettes: ['malva', 'frambuesa', 'jade'],
    layout: {
      navigation: 'sidebar',
      orders: 'order-cards',
      metrics: 'metric-modules',
      support: 'wide-support',
    },
    tokens: {
      canvas: '#F3F0F8',
      surface: '#FFFFFF',
      text: '#322947',
      muted: '#655B75',
      borderDecorative: '#D2CADC',
      borderControl: '#796B8C',
      navSurface: '#FFFFFF',
      navText: '#322947',
      radiusPanel: 20,
      radiusControl: 10,
    },
    appearances: {
      light: {
        canvas: '#F3F0F8',
        surface: '#FFFFFF',
        text: '#322947',
        muted: '#655B75',
        borderDecorative: '#D2CADC',
        borderControl: '#796B8C',
        navSurface: '#FFFFFF',
        navText: '#322947',
      },
      dark: {
        canvas: '#201A29',
        surface: '#2A2235',
        text: '#F5F2FA',
        muted: '#C4B9D2',
        borderDecorative: '#675C78',
        borderControl: '#9B8DAA',
        navSurface: '#1A1521',
        navText: '#F5F2FA',
      },
    },
  },
  {
    id: 'noche',
    label: 'Turno nocturno',
    defaultAppearance: 'dark',
    recommendedPaletteId: 'lima',
    recommendedPalettes: ['lima', 'hielo', 'lavanda'],
    layout: {
      navigation: 'sidebar',
      orders: 'focus-and-queue',
      metrics: 'metrics-band',
      support: 'wide-support',
    },
    tokens: {
      canvas: '#121B20',
      surface: '#1C282E',
      text: '#F2F6F4',
      muted: '#B3C2C5',
      borderDecorative: '#52666F',
      borderControl: '#81989F',
      navSurface: '#0C1419',
      navText: '#F2F6F4',
      radiusPanel: 8,
      radiusControl: 8,
    },
    appearances: {
      dark: {
        canvas: '#121B20',
        surface: '#1C282E',
        text: '#F2F6F4',
        muted: '#B3C2C5',
        borderDecorative: '#52666F',
        borderControl: '#81989F',
        navSurface: '#0C1419',
        navText: '#F2F6F4',
      },
      light: {
        canvas: '#EEF1F0',
        surface: '#FFFFFF',
        text: '#20332E',
        muted: '#50625A',
        borderDecorative: '#BECAC3',
        borderControl: '#65776E',
        navSurface: '#E3EBE6',
        navText: '#20332E',
      },
    },
  },
] as const

export type ThemeId = (typeof THEMES)[number]['id']
export const PALETTES = [
  {
    id: 'bosque',
    name: 'Bosque',
    light: {
      primary: '#285B46',
      onPrimary: '#FFFFFF',
      soft: '#E2EBDE',
      hover: '#224E3C',
    },
    dark: {
      primary: '#A9D5B7',
      onPrimary: '#172314',
      soft: '#294233',
      hover: '#B2D9BE',
    },
  },
  {
    id: 'arcilla',
    name: 'Arcilla',
    light: {
      primary: '#843E2B',
      onPrimary: '#FFFFFF',
      soft: '#F1E1D7',
      hover: '#723525',
    },
    dark: {
      primary: '#E8B49F',
      onPrimary: '#172314',
      soft: '#49342D',
      hover: '#EABCA9',
    },
  },
  {
    id: 'tinta',
    name: 'Tinta',
    light: {
      primary: '#3E4E69',
      onPrimary: '#FFFFFF',
      soft: '#E2E6EF',
      hover: '#35435A',
    },
    dark: {
      primary: '#B7CBEA',
      onPrimary: '#172314',
      soft: '#2B3B51',
      hover: '#BED0EC',
    },
  },
  {
    id: 'cobalto',
    name: 'Cobalto',
    light: {
      primary: '#1754A1',
      onPrimary: '#FFFFFF',
      soft: '#E1ECFA',
      hover: '#14488A',
    },
    dark: {
      primary: '#A6C8FA',
      onPrimary: '#172314',
      soft: '#243A56',
      hover: '#AFCEFA',
    },
  },
  {
    id: 'petroleo',
    name: 'Petróleo',
    light: {
      primary: '#12606A',
      onPrimary: '#FFFFFF',
      soft: '#DDEFF0',
      hover: '#0F535B',
    },
    dark: {
      primary: '#A2DDE7',
      onPrimary: '#172314',
      soft: '#244049',
      hover: '#ABE0E9',
    },
  },
  {
    id: 'indigo',
    name: 'Índigo',
    light: {
      primary: '#444A91',
      onPrimary: '#FFFFFF',
      soft: '#E8E8FA',
      hover: '#3A407D',
    },
    dark: {
      primary: '#BBBDF1',
      onPrimary: '#172314',
      soft: '#333653',
      hover: '#C2C4F2',
    },
  },
  {
    id: 'malva',
    name: 'Malva',
    light: {
      primary: '#614398',
      onPrimary: '#FFFFFF',
      soft: '#EBE3F6',
      hover: '#533A83',
    },
    dark: {
      primary: '#D0B7F2',
      onPrimary: '#172314',
      soft: '#3B314C',
      hover: '#D5BEF3',
    },
  },
  {
    id: 'frambuesa',
    name: 'Frambuesa',
    light: {
      primary: '#943D66',
      onPrimary: '#FFFFFF',
      soft: '#F7E2EB',
      hover: '#7F3458',
    },
    dark: {
      primary: '#EDAECA',
      onPrimary: '#172314',
      soft: '#4B2D3D',
      hover: '#EFB6CF',
    },
  },
  {
    id: 'jade',
    name: 'Jade',
    light: {
      primary: '#25675D',
      onPrimary: '#FFFFFF',
      soft: '#E0F0EA',
      hover: '#205950',
    },
    dark: {
      primary: '#9FD7CA',
      onPrimary: '#172314',
      soft: '#28433D',
      hover: '#A9DBCF',
    },
  },
  {
    id: 'lima',
    name: 'Lima',
    light: {
      primary: '#416315',
      onPrimary: '#FFFFFF',
      soft: '#E8F1D9',
      hover: '#385512',
    },
    dark: {
      primary: '#C1E580',
      onPrimary: '#172314',
      soft: '#2D3F31',
      hover: '#C7E88D',
    },
  },
  {
    id: 'hielo',
    name: 'Hielo',
    light: {
      primary: '#12606A',
      onPrimary: '#FFFFFF',
      soft: '#DDEFF0',
      hover: '#0F535B',
    },
    dark: {
      primary: '#A2DDE7',
      onPrimary: '#172314',
      soft: '#244049',
      hover: '#ABE0E9',
    },
  },
  {
    id: 'lavanda',
    name: 'Lavanda',
    light: {
      primary: '#614398',
      onPrimary: '#FFFFFF',
      soft: '#EBE3F6',
      hover: '#533A83',
    },
    dark: {
      primary: '#D0B7F2',
      onPrimary: '#172314',
      soft: '#3B314C',
      hover: '#D5BEF3',
    },
  },
] as const
export const SEMANTIC_TOKENS = {
  success: {
    foreground: '#22593B',
    background: '#E3F3E8',
  },
  warning: {
    foreground: '#77501A',
    background: '#FFF0D2',
  },
  danger: {
    foreground: '#8D3028',
    background: '#FCE9E7',
  },
  info: {
    foreground: '#234D86',
    background: '#E6EFFC',
  },
} as const

export function presentationTokens(preferences: PresentationPreferences) {
  const theme = THEMES.find((candidate) => candidate.id === preferences.themeId) ?? THEMES[0]
  const appearance = preferences.scheme === 'theme' ? theme.defaultAppearance : preferences.scheme
  const surface = theme.appearances[appearance]
  const palette = (PALETTES.find((candidate) => candidate.id === preferences.paletteId) ??
    PALETTES[0])[appearance]
  return {
    appearance,
    canvas: surface.canvas,
    surface: surface.surface,
    ink: surface.text,
    muted: surface.muted,
    border: surface.borderDecorative,
    controlBorder: surface.borderControl,
    nav: surface.navSurface,
    navInk: surface.navText,
    accent: palette.primary,
    accentText: palette.primary,
    accentInk: palette.onPrimary,
    accentSoft: palette.soft,
    accentHover: palette.hover,
    focus: appearance === 'dark' ? '#FFFFFF' : '#111827',
    radius: theme.tokens.radiusPanel,
    controlRadius: theme.tokens.radiusControl,
    semantic: SEMANTIC_TOKENS,
  }
}

/** Ephemeral preview only: never admitted as a v1 profile or personal preference. */
export function previewCustomPalette(value: unknown, themeId: ThemeId, scheme: 'light' | 'dark') {
  const swatches = parseCustomSwatches(value)
  if (!swatches) return null
  const base = presentationTokens({
    schemaVersion: 2,
    themeId,
    paletteId: 'bosque',
    paletteSource: 'workshop',
    scheme,
    density: 'comfortable',
    logoMode: 'none',
    logoDataUrl: null,
  })
  const accent = deriveCustomAccent(swatches, scheme, base.surface, base.canvas)
  return accent ? { swatches, tokens: { ...base, ...accent } } : null
}
