import { X } from 'lucide-react'
import { Component } from 'react'
import Markdown from 'react-markdown'

export const Loading = () => <p className="muted pad" role="status">Loading…</p>
export const ErrorBox = ({ message, onRetry }) =>
  message ? (
    <div className="error" role="alert">
      {message} {onRetry && <button className="link" onClick={onRetry}>Retry</button>}
    </div>
  ) : null
export const Empty = ({ children }) => <div className="card muted empty">{children}</div>
export const Md = ({ children }) => <div className="md"><Markdown>{children}</Markdown></div>
export const Badge = ({ level }) => <span className={`badge ${level?.toLowerCase()}`}>{level}</span>
export const MockBanner = () => (
  <div className="mock">Mock mode: replies are offline placeholders, <b>not AI generated</b>. Set AI_MODE=gemini and add GEMINI_API_KEY for real AI.</div>
)
export const SetupBanner = () => (
  <div className="mock" role="note">AI is not set up yet. Add <b>GEMINI_API_KEY</b> to <code>backend/.env</code> and restart LearnLoop.</div>
)
export const Guard = ({ q, children }) =>
  q.loading ? <Loading /> : q.error ? <ErrorBox message={q.error} onRetry={q.reload} /> : children(q.data)

export function Drawer({ title, onClose, children }) {
  return (
    <aside className="drawer" aria-label={title} onKeyDown={(e) => e.key === 'Escape' && onClose()}>
      <header>
        <h2>{title}</h2>
        <button className="icon" onClick={onClose} aria-label="Close panel"><X size={18} /></button>
      </header>
      <div className="drawer-body">{children}</div>
    </aside>
  )
}

export class ErrorBoundary extends Component {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  render() {
    if (!this.state.failed) return this.props.children
    return (
      <div className="error" role="alert">
        Something went wrong while showing this page. <button className="link" onClick={() => window.location.reload()}>Reload</button>
      </div>
    )
  }
}
