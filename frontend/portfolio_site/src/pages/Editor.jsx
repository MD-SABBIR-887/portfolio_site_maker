import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { BACKEND_ORIGIN } from '../api'
import { useAuth } from '../auth/useAuth'
import AppBar from '../components/AppBar'
import ConfirmDialog from '../components/ConfirmDialog'
import Icon from '../components/Icon'
import { useToast } from '../components/toast/useToast'
import DetailsPanel from '../components/editor/DetailsPanel'
import ImagesPanel from '../components/editor/ImagesPanel'
import PreviewPane from '../components/editor/PreviewPane'
import SectionsPanel from '../components/editor/SectionsPanel'
import ThemePanel from '../components/editor/ThemePanel'

const TABS = [
  { key: 'details', label: 'Details' },
  { key: 'sections', label: 'Sections' },
  { key: 'theme', label: 'Theme' },
  { key: 'images', label: 'Images' },
]

const SAVE_TEXT = { saving: 'Saving…', saved: 'All changes saved', error: "Couldn't save" }

const withUrls = (asset) => ({
  ...asset,
  absUrl: `${BACKEND_ORIGIN}${asset.url}`,
  fileName: asset.url.split('/').pop(),
})

export default function Editor() {
  const { id } = useParams()
  const [params] = useSearchParams()
  const { api } = useAuth()
  const toast = useToast()

  const linkedTab = TABS.some((t) => t.key === params.get('tab')) ? params.get('tab') : null
  const [portfolio, setPortfolio] = useState(null)
  const [assets, setAssets] = useState([])
  const [loadError, setLoadError] = useState('')
  const [tab, setTab] = useState(linkedTab || 'details')
  const [saveState, setSaveState] = useState('idle')
  const [previewVersion, setPreviewVersion] = useState(0)
  const [generating, setGenerating] = useState('') // '' | 'ai' | 'build'
  const [confirmMode, setConfirmMode] = useState(null) // null | 'ai' | 'build'
  const [exporting, setExporting] = useState(false)
  const flushDetails = useRef(null)

  useEffect(() => {
    let cancelled = false
    Promise.all([api(`/portfolios/${id}/`), api(`/portfolios/${id}/assets/`)])
      .then(([p, a]) => {
        if (cancelled) return
        setPortfolio(p)
        setAssets(a.map(withUrls))
        if (p.sections.length && !linkedTab) setTab('sections')
      })
      .catch((err) => {
        if (!cancelled) setLoadError(err.status === 404 ? "This portfolio doesn't exist, or it isn't yours." : err.message)
      })
    return () => {
      cancelled = true
    }
  }, [api, id, linkedTab])

  const refreshPreview = useCallback(() => setPreviewVersion((v) => v + 1), [])

  const savePortfolio = useCallback(
    async (patch) => {
      setSaveState('saving')
      try {
        const updated = await api(`/portfolios/${id}/`, { method: 'PATCH', body: patch })
        setPortfolio((p) => ({ ...p, title: updated.title, slug: updated.slug, updated_at: updated.updated_at }))
        setSaveState('saved')
        refreshPreview()
      } catch (err) {
        setSaveState('error')
        toast(`Couldn't save: ${err.message}`, 'error')
      }
    },
    [api, id, refreshPreview, toast],
  )

  const setSections = useCallback((sections) => setPortfolio((p) => ({ ...p, sections })), [])

  /** mode 'ai' writes the sections with Gemini; 'build' copies the details as they are (no AI). */
  async function generate(mode) {
    setConfirmMode(null)
    setGenerating(mode)
    try {
      await flushDetails.current?.()
      const res = await api(`/portfolios/${id}/${mode === 'ai' ? 'generate' : 'build'}/`, { method: 'POST', body: {} })
      const fresh = await api(`/portfolios/${id}/`)
      setPortfolio(fresh)
      refreshPreview()
      setTab('sections')
      const skipped = res.skipped?.length ? ` Skipped (no details yet): ${res.skipped.join(', ')}.` : ''
      toast(`Your sections are ready. Open any of them to edit.${skipped}`, 'success')
    } catch (err) {
      const hint = mode === 'ai' && [502, 503].includes(err.status) ? ' You can use "Build without AI" instead.' : ''
      toast(err.message + hint, 'error')
    } finally {
      setGenerating('')
    }
  }

  const requestGenerate = (mode) => (portfolio.sections.length ? setConfirmMode(mode) : generate(mode))

  async function exportZip() {
    setExporting(true)
    try {
      const blob = await api(`/portfolios/${id}/export/`, { responseType: 'blob' })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `${portfolio.slug}.zip`
      link.click()
      setTimeout(() => URL.revokeObjectURL(url), 2000)
      toast('Download started. Unzip it and open index.html.', 'success')
    } catch (err) {
      toast(err.message, 'error')
    } finally {
      setExporting(false)
    }
  }

  function renameOnBlur(e) {
    const title = e.target.value.trim()
    if (!title) e.target.value = portfolio.title
    else if (title !== portfolio.title) savePortfolio({ title })
  }

  if (loadError) {
    return (
      <div className="page">
        <AppBar />
        <main className="center-msg">
          <h1>Can't open this portfolio</h1>
          <p className="lede">{loadError}</p>
          <Link className="btn btn-primary" to="/">Back to your portfolios</Link>
        </main>
      </div>
    )
  }

  if (!portfolio) {
    return (
      <div className="page">
        <AppBar />
        <main className="center-msg" role="status">
          <span className="spinner" />
          <p className="muted">Opening your portfolio…</p>
        </main>
      </div>
    )
  }

  const tabIndex = TABS.findIndex((t) => t.key === tab)

  return (
    <div className="page editor-page">
      <AppBar>
        <Link to="/" className="icon-btn back-link" aria-label="All portfolios">
          <Icon name="back" />
        </Link>
        <input
          key={portfolio.title}
          className="title-input"
          defaultValue={portfolio.title}
          aria-label="Portfolio name"
          maxLength={200}
          onBlur={renameOnBlur}
          onKeyDown={(e) => e.key === 'Enter' && e.currentTarget.blur()}
        />
        {saveState !== 'idle' && (
          <span className={`save-badge is-${saveState}`} role="status">
            {saveState === 'saved' && <Icon name="check" size={14} />}
            {SAVE_TEXT[saveState]}
          </span>
        )}
        <button type="button" className="btn btn-primary btn-sm export-btn" onClick={exportZip} disabled={exporting}>
          <Icon name="download" size={16} /> {exporting ? 'Preparing…' : 'Download ZIP'}
        </button>
      </AppBar>

      <div className="editor">
        <aside className="panel">
          <div className="tabs" role="tablist" style={{ '--i': tabIndex, '--n': TABS.length }}>
            <span className="tabs-indicator" aria-hidden="true" />
            {TABS.map((t) => (
              <button
                key={t.key}
                type="button"
                role="tab"
                id={`tab-${t.key}`}
                aria-selected={tab === t.key}
                aria-controls={`pane-${t.key}`}
                className={`tab${tab === t.key ? ' is-active' : ''}`}
                onClick={() => setTab(t.key)}
              >
                {t.label}
                {t.key === 'sections' && portfolio.sections.length > 0 && (
                  <span className="tab-count">{portfolio.sections.length}</span>
                )}
              </button>
            ))}
          </div>

          <div className="panel-scroll">
            {/* Panels stay mounted so unsaved form state survives tab switches. */}
            <div role="tabpanel" id="pane-details" aria-labelledby="tab-details" hidden={tab !== 'details'} className="pane">
              <DetailsPanel
                initial={portfolio.raw_input}
                assets={assets}
                onSave={savePortfolio}
                flushRef={flushDetails}
                onGenerate={requestGenerate}
                generating={!!generating}
                hasSections={portfolio.sections.length > 0}
              />
            </div>
            <div role="tabpanel" id="pane-sections" aria-labelledby="tab-sections" hidden={tab !== 'sections'} className="pane">
              <SectionsPanel
                portfolioId={portfolio.id}
                sections={portfolio.sections}
                setSections={setSections}
                api={api}
                assets={assets}
                onChanged={refreshPreview}
                onGenerate={requestGenerate}
                generating={!!generating}
              />
            </div>
            <div role="tabpanel" id="pane-theme" aria-labelledby="tab-theme" hidden={tab !== 'theme'} className="pane">
              <ThemePanel theme={portfolio.theme} onSave={savePortfolio} />
            </div>
            <div role="tabpanel" id="pane-images" aria-labelledby="tab-images" hidden={tab !== 'images'} className="pane">
              <ImagesPanel
                portfolioId={portfolio.id}
                assets={assets}
                api={api}
                onUploaded={(a) => setAssets((list) => [withUrls(a), ...list])}
                onDeleted={(assetId) => {
                  setAssets((list) => list.filter((a) => a.id !== assetId))
                  refreshPreview()
                }}
              />
            </div>
          </div>

          {generating && (
            <div className="busy-veil panel-veil" role="status">
              <span className="spinner" />
              <p className="veil-title">{generating === 'ai' ? 'Writing your sections…' : 'Building your sections…'}</p>
              {generating === 'ai' && <p className="muted">This usually takes 10 to 30 seconds.</p>}
            </div>
          )}
        </aside>

        <PreviewPane portfolioId={portfolio.id} version={previewVersion} api={api} />
      </div>

      <ConfirmDialog
        open={!!confirmMode}
        title={confirmMode === 'build' ? 'Rebuild sections from your details?' : 'Rewrite all sections?'}
        confirmLabel={confirmMode === 'build' ? 'Rebuild' : 'Rewrite all'}
        onConfirm={() => generate(confirmMode)}
        onClose={() => setConfirmMode(null)}
      >
        <p>
          {confirmMode === 'build'
            ? 'The hero, skills, experience, projects and contact sections are replaced with your details exactly as you typed them (no AI).'
            : 'AI rewrites the hero, skills, experience, projects and contact sections from your details.'}{' '}
          Your current text is kept in each section's History, so you can restore it.
        </p>
      </ConfirmDialog>
    </div>
  )
}
