import { useEffect, useState } from 'react'
import ConfirmDialog from '../ConfirmDialog'
import Icon from '../Icon'
import { useToast } from '../toast/useToast'

const MAX_BYTES = 5 * 1024 * 1024
const KINDS = [
  { value: 'avatar', label: 'Profile photo' },
  { value: 'project', label: 'Project screenshot' },
  { value: 'other', label: 'Other' },
]

export default function ImagesPanel({ portfolioId, assets, onUploaded, onDeleted, api }) {
  const toast = useToast()
  const [file, setFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [alt, setAlt] = useState('')
  const [kind, setKind] = useState('avatar')
  const [dragging, setDragging] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const [toDelete, setToDelete] = useState(null)
  const [deleting, setDeleting] = useState(false)

  useEffect(() => () => previewUrl && URL.revokeObjectURL(previewUrl), [previewUrl])

  function pick(f) {
    setError('')
    if (!f) return
    if (!f.type.startsWith('image/')) return setError('Choose an image file (JPG, PNG, WebP or GIF).')
    if (f.size > MAX_BYTES) return setError('That image is over 5 MB. Choose a smaller one.')
    setFile(f)
    setPreviewUrl(URL.createObjectURL(f))
    setAlt((a) => a || f.name.replace(/\.[^.]+$/, '').replace(/[-_]+/g, ' '))
  }

  async function upload(e) {
    e.preventDefault()
    if (!file) return
    setUploading(true)
    const body = new FormData()
    body.append('file', file)
    body.append('kind', kind)
    body.append('alt_text', alt.trim())
    try {
      const asset = await api(`/portfolios/${portfolioId}/assets/`, { method: 'POST', body })
      onUploaded(asset)
      toast('Image uploaded. Pick it in Details or a section.', 'success')
      setFile(null)
      setPreviewUrl('')
      setAlt('')
    } catch (err) {
      setError(err.fields?.file || err.message)
    } finally {
      setUploading(false)
    }
  }

  async function confirmDelete() {
    setDeleting(true)
    try {
      await api(`/portfolios/${portfolioId}/assets/${toDelete.id}/`, { method: 'DELETE' })
      onDeleted(toDelete.id)
      setToDelete(null)
    } catch (err) {
      toast(err.message, 'error')
    } finally {
      setDeleting(false)
    }
  }

  return (
    <div className="images">
      <form className="upload" onSubmit={upload}>
        <label
          className={`dropzone${dragging ? ' is-over' : ''}${previewUrl ? ' has-file' : ''}`}
          onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => { e.preventDefault(); setDragging(false); pick(e.dataTransfer.files[0]) }}
        >
          <input type="file" accept="image/*" onChange={(e) => pick(e.target.files[0])} />
          {previewUrl ? (
            <img src={previewUrl} alt="" />
          ) : (
            <>
              <Icon name="upload" size={28} />
              <span className="drop-title">Drop an image here or choose a file</span>
              <span className="muted small">JPG, PNG, WebP or GIF, up to 5 MB</span>
            </>
          )}
        </label>

        {file && (
          <div className="field-grid upload-fields">
            <div className="f">
              <label className="f-label" htmlFor="alt">Description</label>
              <input id="alt" value={alt} maxLength={200} onChange={(e) => setAlt(e.target.value)} />
              <p className="f-hint">Read aloud by screen readers, e.g. “Jane smiling outdoors”.</p>
            </div>
            <div className="f">
              <label className="f-label" htmlFor="kind">Used as</label>
              <select id="kind" value={kind} onChange={(e) => setKind(e.target.value)}>
                {KINDS.map((k) => <option key={k.value} value={k.value}>{k.label}</option>)}
              </select>
            </div>
          </div>
        )}
        {error && <p className="field-error" role="alert">{error}</p>}
        {file && (
          <div className="sform-actions">
            <button type="button" className="btn btn-quiet btn-sm" onClick={() => { setFile(null); setPreviewUrl('') }}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary btn-sm" disabled={uploading}>
              {uploading ? 'Uploading…' : 'Upload image'}
            </button>
          </div>
        )}
      </form>

      {assets.length > 0 && (
        <ul className="asset-grid">
          {assets.map((a) => (
            <li key={a.id} className="asset">
              <img src={a.absUrl} alt={a.alt_text} loading="lazy" />
              <div className="asset-meta">
                <span className="asset-alt">{a.alt_text || a.fileName}</span>
                <span className="muted small">{KINDS.find((k) => k.value === a.kind)?.label}</span>
              </div>
              <button type="button" className="icon-btn asset-delete" onClick={() => setToDelete(a)} aria-label={`Delete ${a.alt_text || a.fileName}`}>
                <Icon name="trash" size={16} />
              </button>
            </li>
          ))}
        </ul>
      )}

      <ConfirmDialog
        open={!!toDelete}
        title="Delete this image?"
        confirmLabel={deleting ? 'Deleting…' : 'Delete image'}
        danger
        busy={deleting}
        onConfirm={confirmDelete}
        onClose={() => setToDelete(null)}
      >
        <p>Sections using it will show no image until you pick another.</p>
      </ConfirmDialog>
    </div>
  )
}
