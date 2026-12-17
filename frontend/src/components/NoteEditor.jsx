import { Trash2 } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { api, token } from '../api'
import { ErrorBox, Loading } from './ui'

export const AUTOSAVE_MS = 800
// Saves are chained per problem so they never arrive out of order, and a
// reopened editor waits for the previous editor's last save before loading.
const queue = new Map()
const unsent = new Map() // text whose save failed, restored when the note is reopened
const settled = (id) => (queue.get(id) || Promise.resolve()).catch(() => {})
const chain = (id, job) => {
  const next = (queue.get(id) || Promise.resolve()).catch(() => {}).then(job)
  queue.set(id, next)
  return next
}

export default function NoteEditor({ problemId, onChanged, flushRef }) {
  const [content, setContent] = useState('')
  const [updated, setUpdated] = useState(null)
  const [status, setStatus] = useState('loading')
  const [error, setError] = useState('')
  const dirty = useRef(null)
  const timer = useRef(null)
  const url = `/problems/${problemId}/note`
  const key = `${token.get()}:${problemId}`
  const changed = useRef(onChanged)
  changed.current = onChanged

  const flush = () => {
    clearTimeout(timer.current)
    const value = dirty.current
    if (value === null) return settled(problemId)
    dirty.current = null
    setStatus('saving')
    return chain(problemId, () => api(url, { method: 'PUT', body: { content: value } })).then(
      (n) => {
        unsent.delete(key)
        setUpdated(n?.updated_at ?? null)
        setError('')
        if (dirty.current === null) setStatus(n ? 'saved' : 'idle')
        changed.current?.(n)
      },
      (e) => {
        if (dirty.current === null) dirty.current = value // keep for retry
        unsent.set(key, dirty.current)
        setError(e.message)
        setStatus('error')
      },
    )
  }
  const flushLatest = useRef(flush)
  flushLatest.current = flush
  if (flushRef) flushRef.current = () => flushLatest.current()

  useEffect(() => {
    let live = true
    ;settled(problemId).then(() => api(url)).then(
      (n) => {
        if (!live) return
        setUpdated(n?.updated_at ?? null)
        const kept = unsent.get(key)
        if (kept !== undefined) {
          dirty.current = kept
          setContent(kept); setError('Your last change was not saved.'); setStatus('error')
        } else {
          setContent(n?.content ?? ''); setStatus(n ? 'saved' : 'idle')
        }
      },
      (e) => { if (live) { setError(e.message); setStatus('failed') } },
    )
    const warn = (e) => { if (dirty.current !== null) { flushLatest.current(); e.preventDefault() } }
    window.addEventListener('beforeunload', warn)
    return () => { live = false; window.removeEventListener('beforeunload', warn); flushLatest.current() }
  }, [problemId]) // eslint-disable-line

  const edit = (value) => {
    setContent(value)
    dirty.current = value
    setStatus('pending')
    clearTimeout(timer.current)
    timer.current = setTimeout(() => flushLatest.current(), AUTOSAVE_MS)
  }

  const remove = async () => {
    if (!window.confirm('Delete this note? This cannot be undone.')) return
    clearTimeout(timer.current)
    dirty.current = null
    try {
      await chain(problemId, () => api(url, { method: 'DELETE' }))
      unsent.delete(key)
      setContent(''); setUpdated(null); setStatus('idle'); setError('')
      changed.current?.(null)
    } catch (e) {
      setError(e.message)
    }
  }

  if (status === 'loading') return <Loading />
  if (status === 'failed') return <ErrorBox message={error} />
  const label = { idle: 'Not saved yet', pending: 'Unsaved changes…', saving: 'Saving…', saved: 'Saved', error: 'Error saving' }[status]
  return (
    <div className="note">
      <textarea aria-label="Note" value={content} maxLength={50000} onChange={(e) => edit(e.target.value)} onBlur={() => flushLatest.current()}
        placeholder="Write in your own words: approach, mistakes, complexity, anything to remember." />
      <div className="row muted small">
        <span role="status" className={status === 'error' ? 'bad' : ''}>{label}</span>
        {updated && <span>· Updated {new Date(updated).toLocaleString()}</span>}
        {status === 'error' && <button className="link" onClick={() => flushLatest.current()}>Retry</button>}
        {updated && <button className="link push" onClick={remove}><Trash2 size={14} /> Delete</button>}
      </div>
      <ErrorBox message={status === 'error' ? error : ''} />
    </div>
  )
}
