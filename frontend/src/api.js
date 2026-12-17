const BASE = import.meta.env.VITE_API_URL || ''

export const token = {
  get: () => localStorage.getItem('ll_token'),
  set: (t) => (t ? localStorage.setItem('ll_token', t) : localStorage.removeItem('ll_token')),
}

export async function api(path, { method = 'GET', body } = {}) {
  let res
  try {
    res = await fetch(`${BASE}/api${path}`, {
      method,
      keepalive: method === 'PUT' && JSON.stringify(body || '').length < 15000,
      headers: {
        'Content-Type': 'application/json',
        'X-Timezone-Offset': String(-new Date().getTimezoneOffset()),
        ...(token.get() && { Authorization: `Bearer ${token.get()}` }),
      },
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new Error('Cannot reach the server. Check your connection and try again.')
  }
  const data = res.status === 204 ? null : await res.json().catch(() => null)
  if (!res.ok) {
    if (res.status === 401 && !path.startsWith('/auth/')) window.dispatchEvent(new Event('ll:logout'))
    const d = data?.detail
    if (!d && res.status >= 500) throw new Error('The server is not responding. Make sure LearnLoop is running, then try again.')
    throw new Error(Array.isArray(d) ? d.map((e) => `${e.loc.at(-1)}: ${e.msg}`).join('; ') : d || `Request failed (${res.status})`)
  }
  return data
}
