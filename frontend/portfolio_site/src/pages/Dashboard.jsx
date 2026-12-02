import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import AppBar from '../components/AppBar'
import ConfirmDialog from '../components/ConfirmDialog'
import Icon from '../components/Icon'
import ThemeThumb from '../components/ThemeThumb'
import { useToast } from '../components/toast/useToast'
import { PRESETS } from '../lib/themes'

const edited = new Intl.DateTimeFormat(undefined, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })

export default function Dashboard() {
  const { api, user } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()
  const [portfolios, setPortfolios] = useState(null) // null = loading
  const [loadError, setLoadError] = useState('')
  const [title, setTitle] = useState('')
  const [creating, setCreating] = useState(false)
  const [toDelete, setToDelete] = useState(null)
  const [deleting, setDeleting] = useState(false)

  useEffect(() => {
    let cancelled = false
    api('/portfolios/')
      .then((list) => !cancelled && setPortfolios(list))
      .catch((err) => !cancelled && setLoadError(err.message))
    return () => {
      cancelled = true
    }
  }, [api])

  async function create(e) {
    e.preventDefault()
    const name = title.trim() || `${user.username}'s portfolio`
    setCreating(true)
    try {
      const p = await api('/portfolios/', { method: 'POST', body: { title: name } })
      navigate(`/portfolios/${p.id}`)
    } catch (err) {
      toast(err.message, 'error')
      setCreating(false)
    }
  }

  async function confirmDelete() {
    setDeleting(true)
    try {
      await api(`/portfolios/${toDelete.id}/`, { method: 'DELETE' })
      setPortfolios((list) => list.filter((p) => p.id !== toDelete.id))
      toast(`Deleted “${toDelete.title}”.`, 'success')
      setToDelete(null)
    } catch (err) {
      toast(err.message, 'error')
    } finally {
      setDeleting(false)
    }
  }

  return (
    <div className="page">
      <AppBar />
      <main className="dash">
        <div className="dash-head">
          <h1>Your portfolios</h1>
          <p className="lede">Each one becomes a site you can preview, restyle and download.</p>
        </div>

        {loadError && <div className="form-alert" role="alert">{loadError}</div>}

        <div className="card-grid">
          <form className="card card-new" onSubmit={create}>
            <span className="card-new-icon" aria-hidden="true">
              <Icon name="plus" size={26} />
            </span>
            <label htmlFor="new-title" className="card-new-label">
              {portfolios?.length ? 'Start another portfolio' : 'Start your first portfolio'}
            </label>
            <input
              id="new-title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Name it, e.g. Design portfolio"
              maxLength={200}
            />
            <button className="btn btn-primary" type="submit" disabled={creating}>
              {creating ? 'Creating…' : 'Create portfolio'}
            </button>
          </form>

          {portfolios === null && !loadError &&
            [0, 1].map((i) => <div key={i} className="card card-skeleton" aria-hidden="true" />)}

          {portfolios?.map((p) => (
            <article key={p.id} className="card card-portfolio">
              <Link to={`/portfolios/${p.id}`} className="card-link">
                <ThemeThumb theme={p.theme} />
                <div className="card-meta">
                  <h2>{p.title}</h2>
                  <p>
                    {PRESETS[p.theme.preset]?.label || p.theme.preset} theme · edited{' '}
                    {edited.format(new Date(p.updated_at))}
                  </p>
                </div>
              </Link>
              <button
                type="button"
                className="icon-btn card-delete"
                onClick={() => setToDelete(p)}
                aria-label={`Delete ${p.title}`}
              >
                <Icon name="trash" />
              </button>
            </article>
          ))}
        </div>
      </main>

      <ConfirmDialog
        open={!!toDelete}
        title="Delete this portfolio?"
        confirmLabel={deleting ? 'Deleting…' : 'Delete portfolio'}
        danger
        busy={deleting}
        onConfirm={confirmDelete}
        onClose={() => setToDelete(null)}
      >
        <p>
          “{toDelete?.title}” and all its sections, history and images will be removed. This can't be undone.
        </p>
      </ConfirmDialog>
    </div>
  )
}
