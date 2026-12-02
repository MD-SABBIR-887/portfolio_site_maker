import { useEffect, useState } from 'react'
import ConfirmDialog from '../ConfirmDialog'
import Icon from '../Icon'
import { useToast } from '../toast/useToast'
import { FieldList } from './FieldEditor'
import { SECTION_FIELDS, SECTION_LABELS, prune, sectionSummary } from '../../lib/fields'

const QUICK_PROMPTS = ['Make it shorter', 'More formal', 'More friendly', 'Fix grammar', 'Add more detail']
const SOURCE_LABELS = {
  generate: 'Generated', regenerate: 'Regenerated', prompt_edit: 'AI edit', manual: 'Edited by you', revert: 'Restored', build: 'Built from details',
}
const when = new Intl.DateTimeFormat(undefined, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })

export default function SectionCard({ section, first, last, expanded, onToggle, onMove, onUpdated, onDeleted, api, assets }) {
  const toast = useToast()
  const [view, setView] = useState('edit')
  const [busy, setBusy] = useState('') // '' | 'ai' | 'regenerate' | 'visible' | 'delete'
  const [confirmDelete, setConfirmDelete] = useState(false)

  async function run(kind, fn, success) {
    setBusy(kind)
    try {
      const updated = await fn()
      if (updated) onUpdated(updated)
      if (success) toast(success, 'success')
      return true
    } catch (err) {
      toast(err.message, 'error')
      return false
    } finally {
      setBusy('')
    }
  }

  const toggleVisible = () =>
    run('visible', () => api(`/sections/${section.id}/`, { method: 'PATCH', body: { visible: !section.visible } }))

  const regenerate = () =>
    run('regenerate', () => api(`/sections/${section.id}/regenerate/`, { method: 'POST' }),
      'Section rewritten. The old version is in History.')

  async function remove() {
    setBusy('delete')
    try {
      await api(`/sections/${section.id}/`, { method: 'DELETE' })
      setConfirmDelete(false)
      onDeleted(section.id)
    } catch (err) {
      toast(err.message, 'error')
      setBusy('')
    }
  }

  const label = SECTION_LABELS[section.type]
  const summary = sectionSummary(section)

  return (
    <article className={`scard${expanded ? ' is-open' : ''}${section.visible ? '' : ' is-hidden'}`}>
      <header className="scard-head">
        <div className="scard-move">
          <button type="button" className="icon-btn" onClick={() => onMove(-1)} disabled={first} aria-label={`Move ${label} up`}>
            <Icon name="up" size={16} />
          </button>
          <button type="button" className="icon-btn" onClick={() => onMove(1)} disabled={last} aria-label={`Move ${label} down`}>
            <Icon name="down" size={16} />
          </button>
        </div>
        <button type="button" className="scard-title" onClick={onToggle} aria-expanded={expanded}>
          <span className={`type-tag type-${section.type}`}>{label}</span>
          <span className="scard-summary">{summary || 'Empty'}</span>
          <Icon name="chevron" className="scard-chevron" />
        </button>
        <button
          type="button"
          className={`icon-btn${section.visible ? '' : ' is-off'}`}
          onClick={toggleVisible}
          disabled={busy === 'visible'}
          aria-pressed={!section.visible}
          aria-label={section.visible ? `Hide ${label} from the site` : `Show ${label} on the site`}
          title={section.visible ? 'Shown on the site' : 'Hidden from the site'}
        >
          <Icon name={section.visible ? 'eye' : 'eyeOff'} />
        </button>
      </header>

      {expanded && (
        <div className="scard-body">
          <div className="subtabs" role="tablist">
            {[['edit', 'Edit', 'edit'], ['ai', 'Ask AI', 'sparkle'], ['history', 'History', 'history']].map(([key, text, icon]) => (
              <button
                key={key}
                type="button"
                role="tab"
                aria-selected={view === key}
                className={`subtab${view === key ? ' is-active' : ''}`}
                onClick={() => setView(key)}
              >
                <Icon name={icon} size={15} /> {text}
              </button>
            ))}
          </div>

          {view === 'edit' && (
            <SectionForm key={section.updated_at} section={section} assets={assets} api={api} onSaved={onUpdated} />
          )}
          {view === 'ai' && (
            <AskAI section={section} api={api} busy={busy === 'ai'}
              onApply={(prompt) => run('ai',
                () => api(`/sections/${section.id}/edit-prompt/`, { method: 'POST', body: { prompt } }),
                'Done. The previous version is in History.')} />
          )}
          {view === 'history' && (
            <History key={section.updated_at} section={section} api={api}
              onRestore={(rev) => run('revert',
                () => api(`/sections/${section.id}/revert/${rev.id}/`, { method: 'POST' }),
                'Version restored.')} />
          )}

          <footer className="scard-foot">
            {section.type !== 'custom' && (
              <button type="button" className="btn btn-quiet btn-sm" onClick={regenerate} disabled={!!busy}>
                <Icon name="refresh" size={16} /> Rewrite from my details
              </button>
            )}
            <button type="button" className="btn btn-quiet btn-sm danger" onClick={() => setConfirmDelete(true)} disabled={!!busy}>
              <Icon name="trash" size={16} /> Delete section
            </button>
          </footer>

          {(busy === 'ai' || busy === 'regenerate') && (
            <div className="busy-veil" role="status">
              <span className="spinner" />
              <p>{busy === 'ai' ? 'Applying your instruction…' : 'Rewriting this section…'}</p>
            </div>
          )}
        </div>
      )}

      <ConfirmDialog
        open={confirmDelete}
        title={`Delete the ${label} section?`}
        confirmLabel={busy === 'delete' ? 'Deleting…' : 'Delete section'}
        danger
        busy={busy === 'delete'}
        onConfirm={remove}
        onClose={() => setConfirmDelete(false)}
      >
        <p>The section and its history will be removed from this portfolio.</p>
      </ConfirmDialog>
    </article>
  )
}

function SectionForm({ section, assets, api, onSaved }) {
  const toast = useToast()
  const [draft, setDraft] = useState(section.content)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const dirty = draft !== section.content

  async function save(e) {
    e.preventDefault()
    setSaving(true)
    setError('')
    try {
      const updated = await api(`/sections/${section.id}/`, {
        method: 'PATCH',
        body: { content: prune(draft) || {} },
      })
      onSaved(updated)
      toast('Changes saved.', 'success')
    } catch (err) {
      setError(err.fields?.content || err.message)
      setSaving(false)
    }
  }

  return (
    <form className="sform" onSubmit={save}>
      <FieldList fields={SECTION_FIELDS[section.type]} value={draft} onChange={setDraft} assets={assets} />
      {error && <p className="field-error" role="alert">{error}</p>}
      <div className="sform-actions">
        <button type="button" className="btn btn-quiet btn-sm" disabled={!dirty || saving}
          onClick={() => { setDraft(section.content); setError('') }}>
          Discard changes
        </button>
        <button type="submit" className="btn btn-primary btn-sm" disabled={!dirty || saving}>
          {saving ? 'Saving…' : 'Save changes'}
        </button>
      </div>
    </form>
  )
}

function AskAI({ section, busy, onApply }) {
  const [prompt, setPrompt] = useState('')
  return (
    <form
      className="askai"
      onSubmit={async (e) => {
        e.preventDefault()
        if (prompt.trim() && (await onApply(prompt.trim()))) setPrompt('')
      }}
    >
      <label className="f-label" htmlFor={`ask-${section.id}`}>
        What should change?
      </label>
      <textarea
        id={`ask-${section.id}`}
        rows={3}
        value={prompt}
        maxLength={1000}
        placeholder="e.g. Make the bio more casual and mention I love hiking"
        onChange={(e) => setPrompt(e.target.value)}
      />
      <div className="chips-row">
        {QUICK_PROMPTS.map((q) => (
          <button key={q} type="button" className="chip-btn" onClick={() => setPrompt(q)}>
            {q}
          </button>
        ))}
      </div>
      <button type="submit" className="btn btn-primary btn-sm" disabled={busy || !prompt.trim()}>
        <Icon name="sparkle" size={16} /> Apply with AI
      </button>
    </form>
  )
}

function History({ section, api, onRestore }) {
  const [revisions, setRevisions] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    api(`/sections/${section.id}/revisions/`)
      .then((list) => !cancelled && setRevisions(list))
      .catch((err) => !cancelled && setError(err.message))
    return () => {
      cancelled = true
    }
  }, [api, section.id])

  if (error) return <p className="field-error">{error}</p>
  if (!revisions) return <p className="muted pad">Loading history…</p>
  if (!revisions.length) return <p className="muted pad">No saved versions yet.</p>

  return (
    <ol className="history">
      {revisions.map((rev, i) => (
        <li key={rev.id} className="history-item">
          <div>
            <p className="history-source">
              {SOURCE_LABELS[rev.source] || rev.source}
              {i === 0 && <span className="badge">Current</span>}
            </p>
            {rev.prompt && <p className="history-prompt">“{rev.prompt}”</p>}
            <p className="muted small">{when.format(new Date(rev.created_at))}</p>
          </div>
          {i > 0 && (
            <button type="button" className="btn btn-quiet btn-sm" onClick={() => onRestore(rev)}>
              Restore
            </button>
          )}
        </li>
      ))}
    </ol>
  )
}
