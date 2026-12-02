import { useId } from 'react'
import Icon from '../Icon'

/** Renders a list of field specs (see lib/fields.js) against an object value. */
export function FieldList({ fields, value, onChange, assets }) {
  const obj = value || {}
  return (
    <div className="field-grid">
      {fields.map((field) => (
        <FieldEditor
          key={field.key}
          field={field}
          value={obj[field.key]}
          onChange={(v) => onChange({ ...obj, [field.key]: v })}
          assets={assets}
        />
      ))}
    </div>
  )
}

export default function FieldEditor({ field, value, onChange, assets = [] }) {
  const id = useId()
  const wide = field.half ? 'span-half' : ''

  const label = (
    <label className="f-label" htmlFor={id}>
      {field.label}
    </label>
  )
  const hint = field.hint ? <p className="f-hint">{field.hint}</p> : null

  switch (field.type) {
    case 'group':
      if (field.flat) return <FieldList fields={field.fields} value={value} onChange={onChange} assets={assets} />
      return (
        <fieldset className="f-group">
          <legend>{field.label}</legend>
          <FieldList fields={field.fields} value={value} onChange={onChange} assets={assets} />
        </fieldset>
      )

    case 'repeat':
      return <RepeatField field={field} value={value} onChange={onChange} assets={assets} />

    case 'textarea':
      return (
        <div className={`f ${wide}`}>
          {label}
          <textarea
            id={id}
            rows={field.rows || 3}
            value={value ?? ''}
            placeholder={field.placeholder}
            onChange={(e) => onChange(e.target.value)}
          />
          {hint}
        </div>
      )

    case 'list':
      return (
        <div className={`f ${wide}`}>
          {label}
          <textarea
            id={id}
            rows={field.rows || 3}
            value={(value || []).join('\n')}
            onChange={(e) => onChange(e.target.value.split('\n'))}
          />
          {hint}
        </div>
      )

    case 'select':
      return (
        <div className={`f ${wide}`}>
          {label}
          <select id={id} value={value ?? ''} onChange={(e) => onChange(e.target.value)}>
            {field.options.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
        </div>
      )

    case 'choice':
      return (
        <fieldset className="f f-choice">
          <legend className="f-label">{field.label}</legend>
          <div className="pills">
            {field.options.map((o) => (
              <label key={o.value} className="pill">
                <input
                  type="radio"
                  name={id}
                  value={o.value}
                  checked={value === o.value}
                  onChange={() => onChange(o.value)}
                />
                <span>{o.label}</span>
              </label>
            ))}
          </div>
        </fieldset>
      )

    case 'bool':
      return (
        <label className="f f-switch">
          <input type="checkbox" checked={!!value} onChange={(e) => onChange(e.target.checked)} />
          <span className="toggle" aria-hidden="true" />
          <span>{field.label}</span>
        </label>
      )

    case 'asset': {
      const chosen = assets.find((a) => a.id === value)
      return (
        <div className={`f f-asset ${wide}`}>
          {label}
          <div className="asset-pick">
            <span className="asset-pick-thumb">
              {chosen ? <img src={chosen.absUrl} alt="" /> : <Icon name="image" />}
            </span>
            <select
              id={id}
              value={value ?? ''}
              onChange={(e) => onChange(e.target.value ? Number(e.target.value) : null)}
            >
              <option value="">No image</option>
              {assets.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.alt_text || a.fileName}
                </option>
              ))}
            </select>
          </div>
          {!assets.length && <p className="f-hint">Upload images in the Images tab first.</p>}
        </div>
      )
    }

    default:
      return (
        <div className={`f ${wide}`}>
          {label}
          <input
            id={id}
            type={field.type === 'url' || field.type === 'email' ? field.type : 'text'}
            value={value ?? ''}
            placeholder={field.placeholder}
            onChange={(e) => onChange(e.target.value)}
          />
          {hint}
        </div>
      )
  }
}

function RepeatField({ field, value, onChange, assets }) {
  const items = value || []
  const update = (i, v) => onChange(items.map((item, j) => (j === i ? v : item)))
  const remove = (i) => onChange(items.filter((_, j) => j !== i))
  const move = (i, d) => {
    const next = [...items]
    ;[next[i], next[i + d]] = [next[i + d], next[i]]
    onChange(next)
  }

  return (
    <fieldset className={`f-repeat${field.compact ? ' compact' : ''}`}>
      {field.label && <legend>{field.label}</legend>}
      {items.map((item, i) => (
        <div className="repeat-item" key={i}>
          <div className="repeat-head">
            <span className="repeat-name">
              {field.itemLabel.charAt(0).toUpperCase() + field.itemLabel.slice(1)} {i + 1}
            </span>
            <div className="repeat-tools">
              <button type="button" className="icon-btn" onClick={() => move(i, -1)} disabled={i === 0} aria-label={`Move ${field.itemLabel} ${i + 1} up`}>
                <Icon name="up" size={16} />
              </button>
              <button type="button" className="icon-btn" onClick={() => move(i, 1)} disabled={i === items.length - 1} aria-label={`Move ${field.itemLabel} ${i + 1} down`}>
                <Icon name="down" size={16} />
              </button>
              <button type="button" className="icon-btn danger" onClick={() => remove(i)} aria-label={`Remove ${field.itemLabel} ${i + 1}`}>
                <Icon name="trash" size={16} />
              </button>
            </div>
          </div>
          <FieldList fields={field.fields} value={item} onChange={(v) => update(i, v)} assets={assets} />
        </div>
      ))}
      <button type="button" className="btn btn-add" onClick={() => onChange([...items, {}])}>
        <Icon name="plus" size={16} /> Add {field.itemLabel}
      </button>
    </fieldset>
  )
}
