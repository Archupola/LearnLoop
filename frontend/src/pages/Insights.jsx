import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { useApi } from '../hooks'
import { Empty, ErrorBox, Guard } from '../components/ui'

const LABELS = { problem_opened: 'Opened', problem_attempted: 'Attempted', problem_solved: 'Solved', note_created: 'Created a note for', note_edited: 'Edited the note for', note_deleted: 'Deleted the note for', revision_session: 'Revised with AI:', teaching_session: 'Started teaching', assessment: 'Got an assessment for' }

const Events = ({ items }) => (
  <ul className="plain">
    {items.map((e) => (
      <li key={e.id} className="listrow">
        <span>{LABELS[e.type] || e.type} <Link to={`/problems/${e.problem_id}`}>{e.title}</Link></span>
        <time className="muted small">{new Date(e.at).toLocaleString()}</time>
      </li>
    ))}
  </ul>
)
const Stats = ({ items }) => (
  <div className="stats">{items.map(([label, value]) => <div key={label} className="card stat"><b>{value}</b><span>{label}</span></div>)}</div>
)
const Bars = ({ title, rows }) => (
  <section className="card">
    <h2>{title}</h2>
    {rows.map((r) => (
      <div key={r.name} className="score">
        <span>{r.name}</span>
        <progress max={r.total} value={r.solved} aria-label={`${r.name} solved`} />
        <b className="small">{r.solved}/{r.total} solved · {r.attempted} tried</b>
      </div>
    ))}
  </section>
)

export function Dashboard() {
  const q = useApi('/dashboard')
  return (
    <Guard q={q}>{(d) => (
      <>
        <h1>Welcome, {d.name}</h1>
        <div className="row">
          <Link className="button primary" to="/problems">Coding problems</Link>
          <Link className="button" to="/notebook">My Notebook</Link>
        </div>
        <Stats items={[['Current streak (days)', d.current_streak], ['Longest streak (days)', d.longest_streak], ['Total problems', d.total_problems], ['Attempted', d.attempted], ['Solved', d.solved], ['Problems with notes', d.notes], ['Teaching sessions completed', d.teaching_completed]]} />
        {d.solved + d.attempted + d.notes + d.teaching_completed === 0 && (
          <section className="card" aria-label="Getting started">
            <h2>Getting started</h2>
            <ol>
              <li>Open <Link to="/problems/1">Two Sum</Link> and try it in the editor.</li>
              <li>Stuck? Use <b>AI Chat</b> for a hint.</li>
              <li>Write what you learned in <b>My Notes</b>.</li>
              <li>Explain it back with <b>Teach AI</b>.</li>
            </ol>
          </section>
        )}
        <section className="card">
          <h2>Learning progress</h2>
          <progress className="wide" max={d.total_problems} value={d.solved} aria-label="Overall solved" />
          <p className="muted small">{d.solved} of {d.total_problems} solved</p>
        </section>
        <section className="card">
          <h2>Recent activity</h2>
          {d.recent.length ? <Events items={d.recent} /> : <p className="muted">Nothing yet. <Link to="/problems/1">Start with Two Sum</Link>.</p>}
        </section>
      </>
    )}</Guard>
  )
}

export function Progress() {
  const q = useApi('/progress')
  const concepts = (title, rows, empty) => (
    <section className="card">
      <h2>{title}</h2>
      {!rows.length && <p className="muted">{empty}</p>}
      {rows.map((c) => (
        <div key={c.problem_id} className="concept">
          <Link to={`/problems/${c.problem_id}`}>{c.title}</Link> — {c.readiness}{c.is_mock && ' (mock assessment)'}
          <div className="muted small">{c.concepts.join(', ')}{c.revision.length > 0 && ` · Revise: ${c.revision.join('; ')}`}</div>
        </div>
      ))}
    </section>
  )
  return (
    <Guard q={q}>{(d) => (
      <>
        <h1>Learning Progress</h1>
        <Stats items={[['Attempted', d.attempted], ['Solved', d.solved], ['Notes created', d.notes], ['Teaching sessions', d.teaching_sessions], ['Current streak', d.current_streak], ['Longest streak', d.longest_streak]]} />
        <Bars title="By category" rows={d.by_category} />
        <Bars title="By difficulty" rows={d.by_difficulty} />
        {concepts('Concepts needing revision', d.needs_revision, 'Teach a problem and get a Gemini assessment to see this. Mock demonstrations are not counted.')}
        {concepts('Concepts with good understanding', d.good_understanding, 'No assessed concepts here yet.')}
      </>
    )}</Guard>
  )
}

export function History() {
  const [events, setEvents] = useState(null)
  const [more, setMore] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const load = (offset) => (setLoading(true), api(`/history?offset=${offset}`).then(
    (d) => { setEvents((e) => [...(offset ? e : []), ...d.events]); setMore(d.has_more); setError('') },
    (e) => setError(e.message)).finally(() => setLoading(false)))
  useEffect(() => { load(0) }, []) // eslint-disable-line
  return (
    <>
      <h1>Learning History</h1>
      <ErrorBox message={error} onRetry={() => load(events?.length || 0)} />
      {!events && !error && <p className="muted" role="status">Loading…</p>}
      {events && !events.length && <Empty>Your activity will appear here once you open a problem.</Empty>}
      {events?.length > 0 && <section className="card"><Events items={events} /></section>}
      {more && <button disabled={loading} onClick={() => load(events.length)}>{loading ? 'Loading…' : 'Load more'}</button>}
    </>
  )
}
