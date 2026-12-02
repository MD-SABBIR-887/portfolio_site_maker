import { useEffect, useRef, useState } from 'react'
import ThemeThumb from '../ThemeThumb'
import { COLOR_ROLES, FONTS, PRESETS, contrastRatio, effectiveColors } from '../../lib/themes'

const HEX = /^#[0-9a-fA-F]{6}$/

function presetTheme(name) {
  const p = PRESETS[name]
  return { preset: name, colors: { ...p.colors }, font_heading: p.font_heading, font_body: p.font_body, mode: p.mode }
}

/** Changes apply instantly here and are saved ~0.5s after the last one. */
export default function ThemePanel({ theme, onSave }) {
  const [draft, setDraft] = useState(theme)
  const [tick, setTick] = useState(0)
  const pending = useRef(null)

  useEffect(() => {
    if (!pending.current) return
    const timer = setTimeout(() => {
      const patch = pending.current
      pending.current = null
      onSave({ theme: patch })
    }, 500)
    return () => clearTimeout(timer)
  }, [tick, onSave])

  function change(patch, nextDraft) {
    const prev = pending.current || {}
    pending.current = patch.preset
      ? { preset: patch.preset } // a new preset resets everything else
      : { ...prev, ...patch, colors: { ...prev.colors, ...patch.colors } }
    if (!pending.current.colors || !Object.keys(pending.current.colors).length) delete pending.current.colors
    setDraft(nextDraft)
    setTick((t) => t + 1)
  }

  const setColor = (key, value) =>
    change({ colors: { [key]: value } }, { ...draft, colors: { ...draft.colors, [key]: value } })

  const colors = effectiveColors(draft)
  const ratio = contrastRatio(colors.text, colors.background)
  const fontOptions = (current) => (FONTS.includes(current) ? FONTS : [current, ...FONTS])

  return (
    <div className="theme">
      <section>
        <h2 className="panel-h">Style</h2>
        <div className="preset-grid">
          {Object.entries(PRESETS).map(([key, p]) => (
            <button
              key={key}
              type="button"
              className={`preset${draft.preset === key ? ' is-active' : ''}`}
              aria-pressed={draft.preset === key}
              onClick={() => draft.preset !== key && change({ preset: key }, presetTheme(key))}
            >
              <ThemeThumb theme={presetTheme(key)} />
              <span>{p.label}</span>
            </button>
          ))}
        </div>
      </section>

      <section>
        <h2 className="panel-h">Mode</h2>
        <div className="segmented" role="group" aria-label="Light or dark mode">
          {['light', 'dark'].map((m) => (
            <button
              key={m}
              type="button"
              className={draft.mode === m ? 'is-active' : ''}
              aria-pressed={draft.mode === m}
              onClick={() => change({ mode: m }, { ...draft, mode: m })}
            >
              {m === 'light' ? 'Light' : 'Dark'}
            </button>
          ))}
        </div>
      </section>

      <section>
        <h2 className="panel-h">Colors</h2>
        <div className="color-list">
          {COLOR_ROLES.map(({ key, label, hint }) => (
            <ColorRow key={key} label={label} hint={hint} value={draft.colors[key]} onChange={(v) => setColor(key, v)} />
          ))}
        </div>
        {ratio < 4.5 && (
          <p className="warn" role="status">
            Text and background contrast is {ratio.toFixed(1)}:1. Aim for at least 4.5:1 so everyone can read it.
          </p>
        )}
      </section>

      <section>
        <h2 className="panel-h">Fonts</h2>
        <div className="field-grid">
          {[['font_heading', 'Headings'], ['font_body', 'Body text']].map(([key, label]) => (
            <div className="f span-half" key={key}>
              <label className="f-label" htmlFor={`font-${key}`}>{label}</label>
              <select
                id={`font-${key}`}
                value={draft[key]}
                style={{ fontFamily: `'${draft[key]}', system-ui` }}
                onChange={(e) => change({ [key]: e.target.value }, { ...draft, [key]: e.target.value })}
              >
                {fontOptions(draft[key]).map((f) => <option key={f} value={f}>{f}</option>)}
              </select>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}

function ColorRow({ label, hint, value, onChange }) {
  const [text, setText] = useState(value)
  const [shown, setShown] = useState(value)
  if (shown !== value) {
    // value changed from outside (e.g. a preset): resync the text box
    setShown(value)
    setText(value)
  }
  return (
    <div className="color-row">
      <label className="swatch" style={{ background: value }}>
        <input type="color" value={value} onChange={(e) => onChange(e.target.value)} aria-label={`${label} color`} />
      </label>
      <div className="color-text">
        <span className="color-name">{label}</span>
        <span className="muted small">{hint}</span>
      </div>
      <input
        className="hex"
        value={text}
        maxLength={7}
        aria-label={`${label} hex value`}
        onChange={(e) => {
          setText(e.target.value)
          if (HEX.test(e.target.value)) onChange(e.target.value.toLowerCase())
        }}
        onBlur={() => setText(value)}
      />
    </div>
  )
}
