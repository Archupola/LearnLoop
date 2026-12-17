import { vi } from 'vitest'

/** In-memory stand-in for the backend that keeps a single note store. */
export function fakeApi(overrides = {}) {
  const user = { id: 1, name: 'Ada', email: 'a@example.com', language: 'python', teaching_mode: 'friendly', ai_style: 'balanced', theme: 'dark' }
  const summary = { id: 1, slug: 'two-sum', title: 'Two Sum', difficulty: 'Easy', category: 'Arrays & Hashing', tags: ['hash map'] }
  const other = { id: 12, slug: 'binary-search', title: 'Binary Search', difficulty: 'Easy', category: 'Binary Search', tags: ['binary search'] }
  const db = { note: null, calls: [] }
  const starter = { python: '# py', java: '// java', cpp: '// cpp', javascript: '// js' }
  const note = () => db.note !== null && { id: 1, problem_id: 1, content: db.note, updated_at: '2026-01-01T10:00:00Z', title: 'Two Sum', category: summary.category, difficulty: 'Easy' }
  const ai = (content) => ({ role: 'assistant', content, is_mock: false, action: 'chat' })
  const session = { id: 5, problem_id: 1, title: 'Two Sum', topic: summary.category, mode: 'friendly', status: 'active', mock: false, assessment: null, messages: [{ id: 1, ...ai('Why a HashMap?') }] }
  const routes = {
    'POST /auth/login': () => ({ token: 't', user }),
    'POST /auth/register': () => ({ token: 't', user }),
    'GET /profile': () => user,
    'GET /health': () => ({ demo_mode: true }),
    'POST /auth/demo': () => ({ token: 'd', user: { ...user, name: 'Demo Learner', is_demo: true } }),
    'GET /dashboard': () => ({ name: 'Ada', recent: [], total_problems: 15, attempted: 0, solved: 0, notes: 0, teaching_completed: 0, current_streak: 0, longest_streak: 0 }),
    'GET /problems': () => [{ ...summary, status: 'not_started', has_note: false }, { ...other, status: 'solved', has_note: false }],
    'GET /problems/1': () => ({ ...summary, status: 'not_started', code: {}, starter, statement: 'Find two numbers.', io: { input: 'a', output: 'b' }, examples: [], constraints: [], edge_cases: [], approaches: [], optimizations: [] }),
    'GET /problems/1/note': () => note() || null,
    'PUT /problems/1/note': (b) => { db.note = b.content; return note() },
    'GET /notes': (_, q) => (note() && db.note.toLowerCase().includes((q.get('search') || '').toLowerCase()) ? [note()] : []),
    'GET /problems/1/mentor': () => ({ messages: [], mock: false }),
    'POST /problems/1/mentor': (b) => ({ user_text: b.message || b.action, reply: ai('Think about complements.') }),
    'GET /problems/1/revision': () => ({ messages: [], mock: false }),
    'POST /problems/1/revision': () => ({ user_text: 'Summarize My Notes', reply: ai(`Summary of: ${db.note}`) }),
    'GET /teaching': () => [],
    'POST /teaching': () => session,
    'POST /teaching/5/messages': (b) => ({ user: { id: 2, role: 'user', content: b.content }, reply: { id: 3, ...ai('What about duplicates?') } }),
    ...overrides,
  }
  vi.stubGlobal('fetch', vi.fn(async (url, { method, body }) => {
    const u = new URL(url, 'http://x')
    const key = `${method} ${u.pathname.replace('/api', '')}`
    db.calls.push(key)
    const handler = routes[key]
    if (!handler) return new Response(JSON.stringify({ detail: `no fake for ${key}` }), { status: 404 })
    const out = handler(body && JSON.parse(body), u.searchParams)
    return out instanceof Response ? out : new Response(JSON.stringify(out))
  }))
  return db
}
export const fail = (status, detail) => () => new Response(JSON.stringify({ detail }), { status })
