import { effectiveColors } from '../lib/themes'

/** A tiny drawing of a portfolio page in the given theme's colors. */
export default function ThemeThumb({ theme, className = '' }) {
  const c = effectiveColors(theme)
  return (
    <div className={`tthumb ${className}`} style={{ background: c.background }} aria-hidden="true">
      <span className="tthumb-nav" style={{ background: c.text }} />
      <span className="tthumb-title" style={{ background: c.text }} />
      <span className="tthumb-line" style={{ background: c.secondary }} />
      <span className="tthumb-line short" style={{ background: c.secondary }} />
      <span className="tthumb-btns">
        <i style={{ background: c.primary }} />
        <i style={{ borderColor: c.primary }} />
      </span>
      <span className="tthumb-dot" style={{ background: c.accent }} />
    </div>
  )
}
