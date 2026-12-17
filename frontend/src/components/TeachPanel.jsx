import { Mic, MicOff, Volume2, VolumeX } from 'lucide-react'
import { useEffect, useState } from 'react'
import { api } from '../api'
import { useVoice } from '../useVoice'
import { Composer, Messages } from './Chat'
import { ErrorBox, Loading, MockBanner, SetupBanner } from './ui'

export const MODES = { friendly: 'Friendly Learning Partner', beginner: 'Beginner Student', interviewer: 'Technical Interviewer', challenge: 'Deep Understanding Challenge' }
const SCORES = { conceptual: 'Conceptual understanding', approach: 'Approach correctness', optimization: 'Optimization reasoning', time_complexity: 'Time complexity', space_complexity: 'Space complexity', edge_cases: 'Edge cases', clarity: 'Explanation clarity' }
const REQUESTS = [['Ask me more questions', 'Ask me more questions.'], ['Explain my mistakes', 'Explain the mistakes in my explanations so far.'], ['Harder question', 'Give me a harder question.'], ['Another approach', "Let's discuss another approach."]]

export function Assessment({ a }) {
  return (
    <section className="card assessment" aria-label="Assessment">
      <h3>{a.readiness}</h3>
      {a.is_mock
        ? <p className="mock">Keyword-based demonstration — <b>not a real evaluation</b>. It only checks which words you used.</p>
        : <p className="muted small">Assessed by AI from what you said.</p>}
      {Object.entries(SCORES).map(([k, label]) => (a.is_mock ? (
        <div key={k} className="score"><span>{label}</span><span /><b className="small">{a.scores[k] ? 'keyword seen' : 'not seen'}</b></div>
      ) : (
        <div key={k} className="score" title={a.evidence?.[k] ? `You said: “${a.evidence[k]}”` : 'No supporting statement found'}>
          <span>{label}</span><meter min="0" max="5" value={a.scores[k]} /><b>{a.scores[k]}/5</b>
        </div>
      )))}
      {a.mistakes?.length > 0 && (
        <div><h4>Mistakes to fix</h4><ul>{a.mistakes.map((m, i) => <li key={i}>You said “{m.said}”. {m.correction}</li>)}</ul></div>
      )}
      {[['Strengths', a.strengths], ['Weaknesses', a.weaknesses], ['Recommended revision', a.revision]].map(([title, list]) =>
        list?.length ? <div key={title}><h4>{title}</h4><ul>{list.map((x, i) => <li key={i}>{x}</li>)}</ul></div> : null)}
    </section>
  )
}

export default function TeachPanel({ problemId, defaultMode = 'friendly' }) {
  const [session, setSession] = useState(null)
  const [past, setPast] = useState(null)
  const [mode, setMode] = useState(defaultMode)
  const [notes, setNotes] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [draft, setDraft] = useState('')
  const [show, setShow] = useState(false)
  const voice = useVoice({ onText: (heard) => setDraft((d) => `${d} ${heard}`.trim()), onError: setError })
  const say = voice.say
  useEffect(() => {
    api(`/teaching?problem_id=${problemId}`).then(setPast, (e) => { setError(e.message); setPast([]) })
  }, [problemId])

  const run = async (job) => {
    setBusy(true); setError('')
    try { await job(); return true } catch (e) { setError(e.message); return false } finally { setBusy(false) }
  }
  const start = () => run(async () => {
    const s = await api('/teaching', { method: 'POST', body: { problem_id: problemId, mode, include_notes: notes } })
    setSession(s); setShow(false); say(s.messages[0].content)
  })
  const open = (id) => run(async () => { const s = await api(`/teaching/${id}`); setSession(s); setShow(!!s.assessment) })
  const send = (content) => run(async () => {
    voice.stopListening()
    const r = await api(`/teaching/${session.id}/messages`, { method: 'POST', body: { content } })
    setSession((s) => ({ ...s, messages: [...s.messages, r.user, r.reply] })); say(r.reply.content)
  })
  const assess = () => run(async () => {
    const assessment = await api(`/teaching/${session.id}/assessment`, { method: 'POST' })
    setSession((s) => ({ ...s, assessment })); setShow(true)
  })
  const finish = () => run(async () => {
    voice.stopListening()
    setSession(await api(`/teaching/${session.id}/finish`, { method: 'POST' }))
  })

  if (!session) {
    if (!past) return <Loading />
    return (
      <div className="stack">
        <p>You are the teacher. Explain this problem and your solution; the AI learner asks follow-up questions.</p>
        <label>Teaching mode
          <select value={mode} onChange={(e) => setMode(e.target.value)}>{Object.entries(MODES).map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
        </label>
        <label className="check"><input type="checkbox" checked={notes} onChange={(e) => setNotes(e.target.checked)} /> Share my saved notes with the AI</label>
        <ErrorBox message={error} />
        <button className="primary" disabled={busy} onClick={start}>{busy ? 'Starting…' : 'Start teaching session'}</button>
        {past.length > 0 && <h3>Previous sessions</h3>}
        {past.map((s) => (
          <button key={s.id} className="listrow" onClick={() => open(s.id)}>
            <span>{MODES[s.mode]} · {new Date(s.created_at).toLocaleDateString()}</span>
            <span className="muted">{s.readiness || (s.status === 'active' ? 'In progress' : 'Finished')}</span>
          </button>
        ))}
      </div>
    )
  }

  const active = session.status === 'active'
  return (
    <>
      <div className="row small muted"><span>{session.title} · {session.topic} · {MODES[session.mode]}{!active && ' · Finished'}</span>
        {voice.canSpeak && active && (
          <button className="icon push" aria-pressed={voice.speaking} aria-label={voice.speaking ? 'Turn off spoken replies' : 'Read replies aloud'} title="Read replies aloud"
            onClick={() => voice.toggleSpeaking(session.messages.findLast((m) => m.role === 'assistant')?.content)}>{voice.speaking ? <Volume2 size={16} /> : <VolumeX size={16} />}</button>
        )}
      </div>
      {session.mock && <MockBanner />}
      {session.configured === false && <SetupBanner />}
      <Messages items={session.messages} busy={busy} />
      {show && session.assessment && <Assessment a={session.assessment} />}
      <div className="chips">
        {active && REQUESTS.map(([label, text]) => <button key={label} disabled={busy} onClick={() => send(`[request] ${text}`)}>{label}</button>)}
        <button disabled={busy} onClick={assess}>{session.assessment ? 'Re-assess' : 'Get assessment'}</button>
        {session.assessment && <button onClick={() => setShow(!show)}>{show ? 'Hide assessment' : 'Show assessment'}</button>}
        {active && <button disabled={busy} onClick={finish}>Finish session</button>}
        <button className="link" onClick={() => { voice.stopListening(); setSession(null); setError(''); api(`/teaching?problem_id=${problemId}`).then(setPast, (e) => setError(e.message)) }}>All sessions</button>
      </div>
      {active ? (
        <Composer busy={busy} error={error} value={draft} onChange={setDraft} onSend={send} placeholder="Explain it in your own words…"
          extra={voice.canListen ? (
            <button type="button" onClick={voice.toggleListening} aria-pressed={voice.listening}>{voice.listening ? <><MicOff size={15} /> Stop</> : <><Mic size={15} /> Speak</>}</button>
          ) : <span className="muted small">Voice input is not supported in this browser.</span>} />
      ) : <ErrorBox message={error} />}
    </>
  )
}
