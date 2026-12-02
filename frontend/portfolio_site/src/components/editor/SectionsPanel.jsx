import { useState } from 'react'
import Icon from '../Icon'
import { useToast } from '../toast/useToast'
import SectionCard from './SectionCard'

export default function SectionsPanel({ portfolioId, sections, setSections, api, assets, onChanged, onGenerate, generating }) {
  const toast = useToast()
  const [openId, setOpenId] = useState(null)
  const [adding, setAdding] = useState(false)

  async function move(index, delta) {
    const previous = sections
    const next = [...sections]
    ;[next[index], next[index + delta]] = [next[index + delta], next[index]]
    setSections(next.map((s, i) => ({ ...s, order: i })))
    try {
      await api(`/portfolios/${portfolioId}/sections/reorder/`, {
        method: 'POST',
        body: { order: next.map((s) => s.id) },
      })
      onChanged()
    } catch (err) {
      setSections(previous)
      toast(err.message, 'error')
    }
  }

  async function addCustom() {
    setAdding(true)
    try {
      const section = await api(`/portfolios/${portfolioId}/sections/`, {
        method: 'POST',
        body: { type: 'custom', content: { heading: 'New section', body: 'Write something here.' } },
      })
      setSections([...sections, section])
      setOpenId(section.id)
      onChanged()
    } catch (err) {
      toast(err.message, 'error')
    } finally {
      setAdding(false)
    }
  }

  const replace = (updated) => {
    setSections(sections.map((s) => (s.id === updated.id ? updated : s)))
    onChanged()
  }

  const removed = (id) => {
    setSections(sections.filter((s) => s.id !== id))
    toast('Section deleted.', 'success')
    onChanged()
  }

  if (!sections.length) {
    return (
      <div className="empty">
        <div className="empty-art" aria-hidden="true">
          <span /><span /><span />
        </div>
        <h2>No sections yet</h2>
        <p className="muted">Fill in your details, then let AI write the hero, skills, experience, projects and contact sections.</p>
        <div className="empty-actions">
          <button type="button" className="btn btn-primary" onClick={() => onGenerate('ai')} disabled={generating}>
            <Icon name="sparkle" /> Generate my site
          </button>
          <button type="button" className="btn btn-olive" onClick={() => onGenerate('build')} disabled={generating}>
            Build without AI
          </button>
          <button type="button" className="btn btn-quiet" onClick={addCustom} disabled={adding}>
            Write a section myself
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="sections">
      <div className="sections-bar">
        <p className="muted">
          {sections.length} section{sections.length === 1 ? '' : 's'}, top to bottom as on the page.
        </p>
        <div className="sections-bar-actions">
          <button type="button" className="btn btn-quiet btn-sm" onClick={() => onGenerate('build')} disabled={generating}>
            <Icon name="refresh" size={16} /> Rebuild from details
          </button>
          <button type="button" className="btn btn-quiet btn-sm" onClick={() => onGenerate('ai')} disabled={generating}>
            <Icon name="sparkle" size={16} /> Rewrite all
          </button>
        </div>
      </div>

      <div className="scard-list">
        {sections.map((section, i) => (
          <SectionCard
            key={section.id}
            section={section}
            first={i === 0}
            last={i === sections.length - 1}
            expanded={openId === section.id}
            onToggle={() => setOpenId(openId === section.id ? null : section.id)}
            onMove={(d) => move(i, d)}
            onUpdated={replace}
            onDeleted={removed}
            api={api}
            assets={assets}
          />
        ))}
      </div>

      <button type="button" className="btn btn-add btn-block" onClick={addCustom} disabled={adding}>
        <Icon name="plus" size={16} /> {adding ? 'Adding…' : 'Add a custom section'}
      </button>
    </div>
  )
}
