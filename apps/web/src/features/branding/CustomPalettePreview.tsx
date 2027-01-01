import { useState, type ChangeEvent } from 'react'
import { THEMES, previewCustomPalette, type ThemeId } from '../../personalization/catalog.js'
import { CUSTOM_SWATCHES, type CustomSwatches } from '../../personalization/custom-palette.js'

const EXAMPLE: CustomSwatches = {
  primary: '#234567',
  secondary: '#AC3489',
  highlight: '#F8C530',
  trim: '#5EF1BC',
}
const LABELS = {
  primary: 'Color principal',
  secondary: 'Color secundario',
  highlight: 'Color destacado',
  trim: 'Color complementario',
} as const

/** Volatile, non-submitting comparison. Never receives a controller or repository. */
export function CustomPalettePreview() {
  const [swatches, setSwatches] = useState<CustomSwatches>(EXAMPLE)
  const [theme, setTheme] = useState<ThemeId>('ritmo')
  const light = previewCustomPalette(swatches, theme, 'light')
  const dark = previewCustomPalette(swatches, theme, 'dark')
  return (
    <details className="custom-palette-preview">
      <summary>Probar colores personalizados</summary>
      <p>
        Laboratorio visual sin guardar. Estos colores no cambian la marca compartida ni tu vista
        personal. La paleta guardada sigue siendo la que seleccionaste en el formulario anterior.
      </p>
      <fieldset aria-label="Colores de prueba" className="custom-palette-swatches">
        <legend>Colores de prueba</legend>
        {CUSTOM_SWATCHES.map((key) => (
          <label key={key}>
            {LABELS[key]}
            <input
              type="text"
              value={swatches[key]}
              maxLength={16}
              autoComplete="off"
              spellCheck={false}
              aria-invalid={!/^#[0-9a-f]{6}$/i.test(swatches[key]) || swatches[key].length !== 7}
              onChange={(event: ChangeEvent<HTMLInputElement>) =>
                setSwatches({ ...swatches, [key]: event.currentTarget.value })
              }
            />
          </label>
        ))}
      </fieldset>
      <label>
        Estructura de la vista de prueba
        <select
          value={theme}
          onChange={(event: ChangeEvent<HTMLSelectElement>) => {
            const chosen = THEMES.find((item) => item.id === event.currentTarget.value)
            if (chosen) setTheme(chosen.id)
          }}
        >
          {THEMES.map((item) => (
            <option key={item.id} value={item.id}>
              {item.label}
            </option>
          ))}
        </select>
      </label>
      {light && dark ? (
        <div className="custom-palette-comparison">
          {(
            [
              ['Vista clara', light],
              ['Vista oscura', dark],
            ] as const
          ).map(([title, preview]) => {
            const t = preview.tokens
            return (
              <section
                key={title}
                aria-label={title}
                className="custom-palette-sample"
                style={{
                  backgroundColor: t.canvas,
                  color: t.ink,
                  borderColor: t.controlBorder,
                  borderRadius: t.radius,
                }}
              >
                <h4>{title}</h4>
                <div
                  className="custom-palette-nav"
                  style={{
                    backgroundColor: t.nav,
                    color: t.navInk,
                    borderBlockStartColor: t.trim,
                  }}
                >
                  <strong>Taller de ejemplo</strong>
                  <small>Órdenes · Clientes · Bicicletas</small>
                </div>
                <div
                  className="custom-palette-surface"
                  style={{ backgroundColor: t.surface, borderColor: t.controlBorder }}
                >
                  <strong>Órdenes de servicio</strong>
                  <span style={{ color: t.accentText }}>Detalle de la orden</span>
                  <span
                    className="custom-palette-action"
                    style={{ backgroundColor: t.accent, color: t.accentInk }}
                  >
                    Acción principal
                  </span>
                  <span
                    className="custom-palette-action"
                    style={{ backgroundColor: t.accentHover, color: t.accentHoverInk }}
                  >
                    Al resaltar
                  </span>
                  <span
                    className="custom-palette-chip"
                    style={{ backgroundColor: t.highlight, color: t.highlightInk }}
                  >
                    Destacado · {t.highlight}
                  </span>
                  <span
                    className="custom-palette-chip"
                    style={{ backgroundColor: t.trim, color: t.trimInk }}
                  >
                    Complemento · {t.trim}
                  </span>
                  <span
                    className="custom-palette-chip"
                    style={{
                      backgroundColor: t.semantic.success.background,
                      color: t.semantic.success.foreground,
                    }}
                  >
                    Sincronizado
                  </span>
                  <small>
                    Acento aplicado: {t.accent}.{' '}
                    {t.accent !== preview.swatches.secondary
                      ? 'Ajustado para distinguir el control.'
                      : 'Coincide con el color secundario.'}
                  </small>
                </div>
              </section>
            )
          })}
        </div>
      ) : (
        <p role="status">Usa cuatro colores RGB válidos, por ejemplo #234567.</p>
      )}
      <button
        type="button"
        onClick={() => {
          setSwatches(EXAMPLE)
          setTheme('ritmo')
        }}
      >
        Restablecer colores de prueba
      </button>
    </details>
  )
}
