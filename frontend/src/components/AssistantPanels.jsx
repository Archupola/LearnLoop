import { useEffect, useState } from 'react'
import { api } from '../api'
import { Composer, Messages } from './Chat'
import { MockBanner, SetupBanner } from './ui'

function useThread(path) {
  const [items, setItems] = useState([])
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')
  const [mock, setMock] = useState(false)
  const [configured, setConfigured] = useState(true)
  useEffect(() => {
    api(path).then((d) => { setItems(d.messages); setMock(d.mock); setConfigured(d.configured !== false) }, (e) => setError(e.message)).finally(() => setBusy(false))
  }, [path])
  const send = async (body) => {
    setBusy(true); setError('')
    try {
      const r = await api(path, { method: 'POST', body })
      setItems((x) => [...x, { role: 'user', content: r.user_text }, r.reply])
      return true
    } catch (e) {
      setError(e.message)
      return false
    } finally {
      setBusy(false)
    }
  }
  return { items, setItems, busy, error, setError, mock, configured, send }
}

const MENTOR = [['explain', 'Explain problem'], ['hint', 'Hint'], ['analyze', 'Find errors in my code'], ['optimize', 'Optimise'], ['alternatives', 'Alternatives'], ['dryrun', 'Dry run'], ['complexity', 'Complexity'], ['edgecases', 'Edge cases']]

export function MentorPanel({ problemId, code, language }) {
  const path = `/problems/${problemId}/mentor`
  const t = useThread(path)
  const ctx = { code, language }
  const hints = t.items.filter((m) => m.role === 'assistant' && m.action === 'hint').length
  const reset = async () => {
    if (!window.confirm('Clear this mentor conversation?')) return
    try {
      await api(path, { method: 'DELETE' })
      t.setItems([])
      t.setError('')
    } catch (e) { t.setError(e.message) }
  }
  return (
    <>
      {t.mock && <MockBanner />}
      {!t.configured && <SetupBanner />}
      <div className="chips">
        {MENTOR.map(([action, label]) => (
          <button key={action} disabled={t.busy} onClick={() => t.send({ action, ...ctx })}>
            {action === 'hint' ? `Hint ${Math.min(3, hints + 1)} of 3` : label}
          </button>
        ))}
        {t.items.length > 0 && <button className="link" disabled={t.busy} onClick={reset}>Clear chat</button>}
      </div>
      <Messages items={t.items} busy={t.busy} empty="Ask for an explanation or a hint. Your current code is shared with the mentor." />
      <Composer busy={t.busy} error={t.error} placeholder="Ask about this problem…" onSend={(message) => t.send({ action: 'chat', message, ...ctx })} />
    </>
  )
}

const REVISION = [['summarize', 'Summarize My Notes'], ['explain', 'Explain My Notes'], ['questions', 'Generate Revision Questions'], ['test', 'Test My Understanding'], ['quiz', 'Quiz Me']]

export function RevisionPanel({ problemId, beforeSend }) {
  const t = useThread(`/problems/${problemId}/revision`)
  const run = async (body) => { await beforeSend?.(); return t.send(body) }
  return (
    <section className="revision" aria-label="AI revision">
      <h3>AI revision</h3>
      {t.mock && <MockBanner />}
      {!t.configured && <SetupBanner />}
      <div className="chips">
        {REVISION.map(([action, label]) => <button key={action} disabled={t.busy} onClick={() => run({ action })}>{label}</button>)}
      </div>
      <Messages items={t.items} busy={t.busy} empty="Revision uses your saved notes for this problem." />
      <Composer busy={t.busy} error={t.error} placeholder="Answer a revision question…" onSend={(message) => run({ action: 'answer', message })} />
    </section>
  )
}
