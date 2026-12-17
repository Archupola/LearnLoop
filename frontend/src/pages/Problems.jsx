import { CheckCircle2, Circle, CircleDot, NotebookPen } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useApi } from '../hooks'
import { Badge, Empty, Guard } from '../components/ui'

const ICONS = { solved: [CheckCircle2, 'Solved'], attempted: [CircleDot, 'Attempted'], not_started: [Circle, 'Not started'] }

export default function Problems() {
  const q = useApi('/problems')
  const [f, set] = useState({ search: '', category: '', difficulty: '', status: '' })
  const select = (key, label, options) => (
    <select aria-label={label} value={f[key]} onChange={(e) => set({ ...f, [key]: e.target.value })}>
      <option value="">{label}: all</option>
      {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
    </select>
  )
  return (
    <>
      <h1>Coding Problems</h1>
      <Guard q={q}>{(rows) => {
        const shown = rows.filter((p) =>
          `${p.title} ${p.tags.join(' ')}`.toLowerCase().includes(f.search.toLowerCase()) &&
          (!f.category || p.category === f.category) && (!f.difficulty || p.difficulty === f.difficulty) &&
          (!f.status || (f.status === 'solved' ? p.status === 'solved' : p.status !== 'solved')))
        return (
          <>
            <div className="filters">
              <input type="search" aria-label="Search problems" placeholder="Search problems or concepts" value={f.search} onChange={(e) => set({ ...f, search: e.target.value })} />
              {select('category', 'Category', [...new Set(rows.map((p) => p.category))].map((c) => [c, c]))}
              {select('difficulty', 'Difficulty', [['Easy', 'Easy'], ['Medium', 'Medium']])}
              {select('status', 'Status', [['solved', 'Solved'], ['unsolved', 'Unsolved']])}
            </div>
            {!shown.length && <Empty>No problems match these filters.</Empty>}
            <ul className="plain">
              {shown.map((p) => {
                const [Icon, label] = ICONS[p.status]
                return (
                  <li key={p.id}>
                    <Link className="listrow card" to={`/problems/${p.id}`}>
                      <span className="row"><Icon size={17} aria-label={label} className={p.status} /> <b>{p.id}. {p.title}</b>{p.has_note && <NotebookPen size={14} aria-label="Has note" />}</span>
                      <span className="row muted small">{p.category} <Badge level={p.difficulty} /></span>
                    </Link>
                  </li>
                )
              })}
            </ul>
          </>
        )
      }}</Guard>
    </>
  )
}
