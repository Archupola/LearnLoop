import { useState } from 'react'
import { api } from '../api'
import { useAuth } from '../auth'
import { MODES } from '../components/TeachPanel'
import { ErrorBox } from '../components/ui'

export default function Settings() {
  const { user, setUser, logout } = useAuth()
  const [form, set] = useState(user)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const bind = (key) => ({ value: form[key], onChange: (e) => { set({ ...form, [key]: e.target.value }); setMessage('') } })
  const select = (key, label, options) => (
    <label>{label}<select {...bind(key)}>{Object.entries(options).map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
  )
  const submit = async (e) => {
    e.preventDefault()
    setError(''); setMessage('')
    const { id, ...body } = form
    try { setUser(await api('/profile', { method: 'PATCH', body })); setMessage('Profile saved') }
    catch (err) { setError(err.message) }
  }
  return (
    <>
      <h1>Profile and Settings</h1>
      <form className="card stack narrow" onSubmit={submit}>
        <label>Name<input required maxLength={100} {...bind('name')} /></label>
        <label>Email<input type="email" required {...bind('email')} /></label>
        {select('language', 'Preferred programming language', { python: 'Python', java: 'Java', cpp: 'C++', javascript: 'JavaScript' })}
        {select('teaching_mode', 'Preferred teaching mode', MODES)}
        {select('ai_style', 'AI response preference', { concise: 'Concise', balanced: 'Balanced', detailed: 'Detailed' })}
        {select('theme', 'Theme', { dark: 'Dark', light: 'Light' })}
        <ErrorBox message={error} />
        <div className="row"><button className="primary">Save changes</button><span role="status">{message}</span></div>
      </form>
      <button onClick={logout}>Log out</button>
    </>
  )
}
