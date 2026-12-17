import { Send } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { ErrorBox, Md } from './ui'

export function Messages({ items, busy, empty }) {
  const end = useRef(null)
  // scroll only the message list, never the surrounding panel or page
  useEffect(() => { const box = end.current?.parentElement; if (box) box.scrollTop = box.scrollHeight }, [items.length, busy])
  return (
    <div className="messages" aria-live="polite">
      {!items.length && !busy && <p className="muted">{empty}</p>}
      {items.map((m, i) => (
        <div key={m.id ?? `p${i}`} className={`msg ${m.role}`}>
          {m.role === 'assistant' && typeof m.is_mock === 'boolean' && (
            <span className={`source ${m.is_mock ? 'is-mock' : ''}`}>{m.is_mock ? 'Mock · not AI' : 'AI · Assistant'}</span>
          )}
          {m.role === 'assistant' ? <Md>{m.content}</Md> : m.content.replace(/^\[request\] /, '')}
        </div>
      ))}
      {busy && <div className="msg assistant muted">Thinking…</div>}
      <div ref={end} />
    </div>
  )
}

/** onSend returns true on success; the draft is kept on failure. */
export function Composer({ onSend, busy, error, placeholder, extra, value, onChange }) {
  const [own, setOwn] = useState('')
  const text = value ?? own
  const setText = onChange ?? setOwn
  const submit = async (e) => {
    e.preventDefault()
    const t = text.trim()
    if (!t || busy) return
    if (await onSend(t)) setText('')
  }
  return (
    <form className="composer" onSubmit={submit}>
      <ErrorBox message={error} />
      <textarea
        aria-label="Message" rows={3} maxLength={4000} placeholder={placeholder} value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing && submit(e)}
      />
      <div className="row">
        {extra}
        <button className="primary push" disabled={busy || !text.trim()}><Send size={15} /> Send</button>
      </div>
    </form>
  )
}
