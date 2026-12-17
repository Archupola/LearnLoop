import { Bot, Copy, GraduationCap, NotebookPen, RotateCcw, Save, Play } from 'lucide-react'
import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { MentorPanel, RevisionPanel } from '../components/AssistantPanels'
import NoteEditor from '../components/NoteEditor'
import TeachPanel from '../components/TeachPanel'
import { Badge, Drawer, ErrorBox, Guard, Loading, Md } from '../components/ui'
import { useApi } from '../hooks'

const CodeEditor = lazy(() => import('../components/CodeEditor'))
const LANGS = { python: 'Python', cpp: 'C++', java: 'Java', javascript: 'JavaScript' }

export default function Workspace() {
  const { id } = useParams()
  const q = useApi(`/problems/${id}`)
  if (q.error) return <><ErrorBox message={q.error} onRetry={q.reload} /><Link to="/problems">Back to all problems</Link></>
  return <Guard q={q}>{(p) => <Loaded key={p.id} p={p} />}</Guard>
}

function Loaded({ p }) {
  const { user } = useAuth()
  const [language, setLanguage] = useState(user.language)
  const [codes, setCodes] = useState(() => ({ ...p.starter, ...p.code }))
  const [status, setStatus] = useState(p.status)
  const [panel, setPanel] = useState(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [running, setRunning] = useState(false)
  const [runInput, setRunInput] = useState('')
  const [runResult, setRunResult] = useState(null)
  const [expectedOutput, setExpectedOutput] = useState('')
  const unsaved = useRef({})
  const flushNote = useRef(null)
  const code = codes[language]

  const act = async (job, done) => {
    setError(''); setMessage('')
    try { await job(); setMessage(done) } catch (e) { setError(e.message) }
  }
  const save = () => act(async () => {
    const r = await api(`/problems/${p.id}/code`, { method: 'PUT', body: { language, code } })
    delete unsaved.current[language]
    setStatus(r.status)
  }, 'Code saved')
  const runCode = async () => {
  setRunning(true)
  setError('')
  setMessage('')
  setRunResult(null)

  try {
    const result = await api('/run', {
      method: 'POST',
      body: { language, code, stdin: runInput },
    })
    setRunResult(result)
  } catch (e) {
    setError(e.message)
  } finally {
    setRunning(false)
  }
}
  const mark = (value) => act(async () => setStatus((await api(`/problems/${p.id}/status`, { method: 'PUT', body: { status: value } })).status), `Marked ${value}`)
  const change = (value) => {
    setCodes((c) => ({ ...c, [language]: value }))
    unsaved.current[language] = value
    setMessage('Unsaved changes')
  }
  const reset = () => window.confirm('Replace your code with the starter code?') && change(p.starter[language])
  useEffect(() => {
    const warn = (e) => Object.keys(unsaved.current).length && e.preventDefault()
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [])
  // Save edited drafts when leaving the problem.
  useEffect(() => () => {
    Object.entries(unsaved.current).forEach(([lang, value]) =>
      api(`/problems/${p.id}/code`, { method: 'PUT', body: { language: lang, code: value } }).catch(() => {}))
  }, [p.id])

  const panels = [['mentor', 'AI Mentor', Bot], ['notes', 'Notes', NotebookPen], ['teach', 'Teach AI', GraduationCap]]
  return (
    <div className={`workspace ${panel ? 'with-panel' : ''}`}>
      <section className="statement pane" aria-label="Problem">
        <h1>{p.title}</h1>
        <div className="row small"><Badge level={p.difficulty} /><span className="muted">{p.category}</span></div>
        <div className="chips">{p.tags.map((t) => <span key={t} className="tag">{t}</span>)}</div>
        <Md>{p.statement}</Md>
        <p><b>Input:</b> {p.io.input}<br /><b>Output:</b> {p.io.output}</p>
        {p.examples.map((e, i) => (
          <div key={i}><h3>Example {i + 1}</h3><pre>{`Input:  ${e.input}\nOutput: ${e.output}`}</pre><p className="muted small">{e.explanation}</p></div>
        ))}
        <h3>Constraints</h3><ul>{p.constraints.map((c) => <li key={c}>{c}</li>)}</ul>
        <details><summary>Edge cases to consider</summary><ul>{p.edge_cases.map((c) => <li key={c}>{c}</li>)}</ul></details>
        <details><summary>Reference approaches (spoilers)</summary>
          {p.approaches.map((a) => <p key={a.name}><b>{a.name}</b>: {a.idea}<br /><span className="muted">Time {a.time} · Space {a.space}</span></p>)}
          <ul>{p.optimizations.map((o) => <li key={o}>{o}</li>)}</ul>
        </details>
      </section>

      <section className="coding pane" aria-label="Editor">
        <div className="row toolbar">
          <select aria-label="Language" value={language} onChange={(e) => setLanguage(e.target.value)}>
            {Object.entries(LANGS).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
          <button className="primary" onClick={runCode} disabled={running || !code.trim()}>
  <Play size={14} /> {running ? 'Running...' : 'Run'}
</button>
          <button onClick={save}><Save size={14} /> Save</button>
          <button onClick={() => act(() => navigator.clipboard.writeText(code), 'Copied')}><Copy size={14} /> Copy</button>
          <button onClick={reset}><RotateCcw size={14} /> Reset</button>
        </div>
        <div className="editor">
          <Suspense fallback={<Loading />}>
            <CodeEditor language={language} value={code} onChange={change} theme={user.theme} />
          </Suspense>
        </div>
        <ErrorBox message={error} />
        <div className="row">
          <span role="status" className="small muted">{message}</span>
          <button className="push" aria-pressed={status === 'attempted'} onClick={() => mark('attempted')}>Mark attempted</button>
          <button className="primary" aria-pressed={status === 'solved'} onClick={() => mark('solved')}>{status === 'solved' ? 'Solved ✓' : 'Mark solved'}</button>
        </div>
        <div className="run-panel">
  <h3>Program Input (stdin)</h3>
  <textarea
    value={runInput}
    onChange={(e) => setRunInput(e.target.value)}
    placeholder="Enter input for your program..."
    rows={3}
  />
    <h3>Expected Output</h3>
  <textarea
    value={expectedOutput}
    onChange={(e) => setExpectedOutput(e.target.value)}
    placeholder="Enter the expected output..."
    rows={3}
  />
  <h3>Execution Output</h3>
  {running && <p className="muted">Running your code...</p>}
  {runResult && (
    <div>
      <pre>{runResult.stdout || 'No output produced.'}</pre>
      {runResult.stderr && <pre>{runResult.stderr}</pre>}
      <p className="small muted">
        Exit code: {runResult.exit_code}
        {runResult.timed_out ? ' · Time limit exceeded' : ''}
      </p>
    </div>
  )}
    {runResult && expectedOutput.trim() && (
    <p className="small">
      Test Result:{' '}
      {runResult.exit_code === 0 &&
      !runResult.timed_out &&
      runResult.stdout.trim() === expectedOutput.trim()
        ? '✅ Passed'
        : '❌ Failed'}
    </p>
  )}
</div>
      </section>

      {panel && (
        <Drawer title={panels.find((x) => x[0] === panel)[1]} onClose={() => setPanel(null)}>
          {panel === 'mentor' && <MentorPanel problemId={p.id} code={code} language={language} />}
          {panel === 'notes' && (<>
            <NoteEditor problemId={p.id} flushRef={flushNote} />
            <RevisionPanel problemId={p.id} beforeSend={() => flushNote.current?.()} />
          </>)}
          {panel === 'teach' && <TeachPanel problemId={p.id} defaultMode={user.teaching_mode} />}
        </Drawer>
      )}
      <nav className="rail" aria-label="Problem tools">
        {panels.map(([key, label, Icon]) => (
          <button key={key} aria-pressed={panel === key} title={label} onClick={() => setPanel(panel === key ? null : key)}>
            <Icon size={19} /><span>{label}</span>
          </button>
        ))}
      </nav>
    </div>
  )
}
