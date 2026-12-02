import { useEffect, useState } from 'react'
import Icon from '../Icon'

const DEVICES = [
  { key: 'phone', label: 'Phone', width: '390px' },
  { key: 'tablet', label: 'Tablet', width: '768px' },
  { key: 'desktop', label: 'Desktop', width: '100%' },
]

/** Live preview: refetches the rendered site ~0.4s after any saved change. */
export default function PreviewPane({ portfolioId, version, api }) {
  const [html, setHtml] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [device, setDevice] = useState('desktop')

  useEffect(() => {
    let cancelled = false
    const timer = setTimeout(async () => {
      setLoading(true)
      try {
        const text = await api(`/portfolios/${portfolioId}/preview/`, { responseType: 'text' })
        if (!cancelled) {
          setHtml(text)
          setError('')
        }
      } catch (err) {
        if (!cancelled) setError(err.message)
      } finally {
        if (!cancelled) setLoading(false)
      }
    }, version === 0 ? 0 : 400)
    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [api, portfolioId, version])

  const width = DEVICES.find((d) => d.key === device).width

  return (
    <section className="stage" aria-label="Live preview">
      <div className="stage-bar">
        <p className="stage-title">Live preview</p>
        <div className="segmented on-dark" role="group" aria-label="Preview width">
          {DEVICES.map((d) => (
            <button
              key={d.key}
              type="button"
              className={device === d.key ? 'is-active' : ''}
              aria-pressed={device === d.key}
              onClick={() => setDevice(d.key)}
            >
              <Icon name={d.key} size={16} />
              <span>{d.label}</span>
            </button>
          ))}
        </div>
      </div>

      <div className="stage-canvas">
        <div className="frame" style={{ width }}>
          <div className={`frame-progress${loading ? ' is-loading' : ''}`} />
          {error ? (
            <div className="frame-error">
              <p>{error}</p>
            </div>
          ) : (
            <iframe title="Site preview" srcDoc={html} sandbox="" />
          )}
        </div>
      </div>
    </section>
  )
}
