import { createContext, useContext, useEffect, useState } from 'react'
import { api, token } from './api'

const Ctx = createContext(null)
export const useAuth = () => useContext(Ctx)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(undefined)
  const [error, setError] = useState('')
  const load = () => {
    setError('')
    if (!token.get()) return setUser(null)
    api('/profile').then(setUser, (e) => (token.get() ? setError(e.message) : setUser(null)))
  }
  useEffect(() => {
    const out = () => { token.set(null); setUser(null) }
    window.addEventListener('ll:logout', out)
    load()
    return () => window.removeEventListener('ll:logout', out)
  }, [])
  useEffect(() => { document.documentElement.dataset.theme = user?.theme || 'dark' }, [user?.theme])

  const signIn = async (path, body) => {
    const r = await api(path, { method: 'POST', body })
    token.set(r.token)
    setUser(r.user)
  }
  const logout = async () => {
    await api('/auth/logout', { method: 'POST' }).catch(() => {})
    token.set(null)
    setUser(null)
  }
  return <Ctx.Provider value={{ user, setUser, signIn, logout, error, retry: load }}>{children}</Ctx.Provider>
}
