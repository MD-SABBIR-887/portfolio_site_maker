import { useCallback, useEffect, useRef, useState } from 'react'
import Icon from '../Icon'
import FieldEditor from './FieldEditor'
import { DETAIL_STEPS, cleanRawInput } from '../../lib/fields'

function isFilled(key, value) {
  const v = cleanRawInput(key, value)
  return Array.isArray(v) ? v.length > 0 : Object.keys(v).length > 0
}

/** The wizard. Each step autosaves its own raw_input key ~0.8s after typing stops. */
export default function DetailsPanel({ initial, assets, onSave, flushRef, onGenerate, generating, hasSections }) {
  const [form, setForm] = useState(() => initial || {})
  const [step, setStep] = useState(0)
  const dirty = useRef(new Set())
  const latest = useRef(form)

  useEffect(() => {
    latest.current = form
  }, [form])

  const flush = useCallback(async () => {
    if (!dirty.current.size) return
    const keys = [...dirty.current]
    dirty.current.clear()
    const raw = {}
    for (const key of keys) raw[key] = cleanRawInput(key, latest.current[key])
    await onSave({ raw_input: raw })
  }, [onSave])

  // Let the editor save pending changes before generating.
  useEffect(() => {
    flushRef.current = flush
  }, [flush, flushRef])

  useEffect(() => {
    if (!dirty.current.size) return
    const timer = setTimeout(flush, 800)
    return () => clearTimeout(timer)
  }, [form, flush])

  const update = (key, value) => {
    dirty.current.add(key)
    setForm((f) => ({ ...f, [key]: value }))
  }

  const current = DETAIL_STEPS[step]
  const last = step === DETAIL_STEPS.length - 1

  return (
    <div className="details">
      <nav className="steps" aria-label="Form steps">
        {DETAIL_STEPS.map((s, i) => (
          <button
            key={s.key}
            type="button"
            className={`step${i === step ? ' is-current' : ''}`}
            aria-current={i === step ? 'step' : undefined}
            onClick={() => setStep(i)}
          >
            <span className="step-dot">{isFilled(s.key, form[s.key]) ? <Icon name="check" size={13} /> : i + 1}</span>
            {s.label}
          </button>
        ))}
      </nav>

      <section className="step-body" key={current.key}>
        <h2>{current.label}</h2>
        <p className="muted">{current.intro}</p>
        <FieldEditor
          field={current.field}
          value={form[current.key]}
          onChange={(v) => update(current.key, v)}
          assets={assets}
        />
      </section>

      <div className="step-actions">
        {step > 0 && (
          <button type="button" className="btn btn-quiet" onClick={() => setStep(step - 1)}>
            Back
          </button>
        )}
        {!last ? (
          <button type="button" className="btn btn-olive" onClick={() => setStep(step + 1)}>
            Next: {DETAIL_STEPS[step + 1].label}
          </button>
        ) : (
          <>
            <button type="button" className="btn btn-quiet push" onClick={() => onGenerate('build')} disabled={generating}>
              Build without AI
            </button>
            <button type="button" className="btn btn-primary btn-lg" onClick={() => onGenerate('ai')} disabled={generating}>
              <Icon name="sparkle" />
              {hasSections ? 'Rewrite all sections' : 'Generate my site'}
            </button>
          </>
        )}
      </div>
      {last && (
        <p className="muted small step-note">"Build without AI" uses your details exactly as typed, including your photo.</p>
      )}
    </div>
  )
}
