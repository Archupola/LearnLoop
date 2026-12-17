import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api'
import { RevisionPanel } from '../components/AssistantPanels'
import NoteEditor from '../components/NoteEditor'
import { Badge, Empty, ErrorBox, Loading } from '../components/ui'

export default function Notebook() {
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('')
  const [notes, setNotes] = useState(null)
  const [categories, setCategories] = useState([])
  const [error, setError] = useState('')
  const [params, setParams] = useSearchParams()
  const open = Number(params.get('open')) || null
  const flushNote = useRef(null)
  const request = useRef(0)

  const load = useCallback(() => {
    const n = ++request.current
    api(`/notes?${new URLSearchParams({ search, category })}`).then(
      (d) => { if (n === request.current) { setNotes(d); setError('') } },
      (e) => n === request.current && setError(e.message))
  }, [search, category])
  useEffect(() => { const t = setTimeout(load, 200); return () => clearTimeout(t) }, [load])
  useEffect(() => { api('/problems').then((p) => setCategories([...new Set(p.map((x) => x.category))]), () => {}) }, [])

  return (
    <>
      <h1>My Notebook</h1>
      <div className="filters">
        <input type="search" aria-label="Search notes" placeholder="Search by problem or note text" value={search} onChange={(e) => setSearch(e.target.value)} />
        <select aria-label="Category" value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">Category: all</option>
          {categories.map((c) => <option key={c}>{c}</option>)}
        </select>
      </div>
      <ErrorBox message={error} onRetry={load} />
      <div className={`notebook ${open ? 'with-panel' : ''}`}>
        <div>
          {!notes && !error && <Loading />}
          {notes && !notes.length && <Empty>{search || category ? 'No notes match.' : <>No notes yet. Open a <Link to="/problems">problem</Link> and choose My Notes.</>}</Empty>}
          {notes?.map((n) => (
            <button key={n.id} className="notecard card" aria-pressed={open === n.problem_id} onClick={() => setParams({ open: n.problem_id })}>
              <span className="row"><b>{n.title}</b><Badge level={n.difficulty} /></span>
              <span className="muted small">{n.category} · {new Date(n.updated_at).toLocaleString()}</span>
              <span className="preview">{n.content.slice(0, 160) || '(empty)'}</span>
            </button>
          ))}
        </div>
        {open && (
          <section className="card open-note" key={open} aria-label="Open note">
            <div className="row">
              <h2>{notes?.find((n) => n.problem_id === open)?.title || 'Note'}</h2>
              <Link className="push" to={`/problems/${open}`}>Go to problem</Link>
              <button className="link" onClick={async () => { await flushNote.current?.(); setParams({}); load() }}>Close</button>
            </div>
            <NoteEditor problemId={open} flushRef={flushNote} onChanged={(n) => { load(); if (!n) setParams({}) }} />
            <RevisionPanel problemId={open} beforeSend={() => flushNote.current?.()} />
          </section>
        )}
      </div>
    </>
  )
}
