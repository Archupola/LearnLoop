import { useEffect, useState } from 'react'
import { Link, Navigate } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { ErrorBox } from '../components/ui'

export default function AuthPage({ register }) {
  const { user, signIn } = useAuth()
  const [form, set] = useState({ name: '', email: '', password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [demo, setDemo] = useState(false)
  useEffect(() => { api('/health').then((h) => setDemo(!!h?.demo_mode), () => {}) }, [])
  if (user) return <Navigate to="/" replace />
  const tryDemo = async () => {
    setBusy(true); setError('')
    try { await signIn('/auth/demo') } catch (err) { setError(err.message); setBusy(false) }
  }
  const submit = async (e) => {
    e.preventDefault()
    setBusy(true); setError('')
    const { name, ...login } = form
    try { await signIn(register ? '/auth/register' : '/auth/login', register ? form : login) }
    catch (err) { setError(err.message); setBusy(false) }
  }
  const field = (key, label, type, extra) => (
    <label>{label}<input type={type} required value={form[key]} onChange={(e) => set({ ...form, [key]: e.target.value })} {...extra} /></label>
  )
  return (
    <main className="auth">
      <form className="card stack" onSubmit={submit}>
        <div><h1>LearnLoop</h1><p className="muted">Learn. Remember. Explain. Repeat.</p></div>
        {register && field('name', 'Name', 'text', { maxLength: 100, autoComplete: 'name' })}
        {field('email', 'Email', 'email', { autoComplete: 'email' })}
        {field('password', 'Password', 'password', { minLength: register ? 8 : 1, autoComplete: register ? 'new-password' : 'current-password' })}
        <ErrorBox message={error} />
        <button className="primary" disabled={busy}>{register ? 'Create account' : 'Sign in'}</button>
        <p className="small">{register ? <>Have an account? <Link to="/login">Sign in</Link></> : <>New here? <Link to="/register">Create an account</Link></>}</p>
        {demo && (
          <>
            <button type="button" disabled={busy} onClick={tryDemo}>Try the demo</button>
            <p className="small muted">Opens a temporary account with sample data, kept apart from real accounts.</p>
          </>
        )}
      </form>
    </main>
  )
}
