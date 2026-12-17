import { act, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import App from '../App'
import { Assessment } from '../components/TeachPanel'
import { AuthProvider } from '../auth'
import { fail, fakeApi } from './fakeApi'

const start = (path, signedIn = true) => {
  if (signedIn) localStorage.setItem('ll_token', `t${Math.random()}`) // unique per test
  render(<MemoryRouter initialEntries={[path]}><AuthProvider><App /></AuthProvider></MemoryRouter>)
  return userEvent.setup()
}
const nav = (name) => screen.getByRole('link', { name })

test('protected routes redirect to login, then login works', async () => {
  fakeApi()
  const u = start('/notebook', false)
  await u.type(await screen.findByLabelText('Email'), 'a@example.com')
  await u.type(screen.getByLabelText('Password'), 'password123')
  await u.click(screen.getByRole('button', { name: 'Sign in' }))
  expect(await screen.findByText('Welcome, Ada')).toBeInTheDocument()
})

test('registration shows server errors', async () => {
  fakeApi({ 'POST /auth/register': fail(409, 'An account with this email already exists.') })
  const u = start('/register', false)
  await u.type(await screen.findByLabelText('Name'), 'Ada')
  await u.type(screen.getByLabelText('Email'), 'a@example.com')
  await u.type(screen.getByLabelText('Password'), 'password123')
  await u.click(screen.getByRole('button', { name: 'Create account' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('already exists')
})

test('navigation, problem filtering and selection', async () => {
  fakeApi()
  const u = start('/')
  await screen.findByText('Welcome, Ada')
  await u.click(nav('Coding Problems'))
  expect(await screen.findByText(/Two Sum/)).toBeInTheDocument()
  await u.selectOptions(screen.getByLabelText('Status'), 'unsolved')
  expect(screen.queryByText(/12\. Binary Search/)).not.toBeInTheDocument()
  await u.type(screen.getByLabelText('Search problems'), 'zzz')
  expect(screen.getByText('No problems match these filters.')).toBeInTheDocument()
  await u.clear(screen.getByLabelText('Search problems'))
  await u.click(screen.getByText(/Two Sum/))
  expect(await screen.findByText('Find two numbers.')).toBeInTheDocument()
  expect(await screen.findByLabelText('Code editor')).toHaveValue('# py')
  await u.selectOptions(screen.getByLabelText('Language'), 'java')
  expect(screen.getByLabelText('Code editor')).toHaveValue('// java')
})

test('AI chat opens in a panel, replies and closes', async () => {
  fakeApi()
  const u = start('/problems/1')
  await u.click(await screen.findByRole('button', { name: 'AI Mentor' }))
  await u.type(await screen.findByLabelText('Message'), 'help me')
  await u.click(screen.getByRole('button', { name: 'Send' }))
  expect(await screen.findByText('Think about complements.')).toBeInTheDocument()
  expect(screen.getByText('AI · Gemini')).toBeInTheDocument()
  await u.click(screen.getByRole('button', { name: 'Close panel' }))
  expect(screen.queryByText('Think about complements.')).not.toBeInTheDocument()
  expect(screen.getByText('Find two numbers.')).toBeInTheDocument()
})

test('AI errors are shown and the draft is kept', async () => {
  fakeApi({ 'POST /problems/1/mentor': fail(429, 'AI rate limit or quota reached.') })
  const u = start('/problems/1')
  await u.click(await screen.findByRole('button', { name: 'AI Mentor' }))
  await u.type(await screen.findByLabelText('Message'), 'help me')
  await u.click(screen.getByRole('button', { name: 'Send' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('rate limit')
  expect(screen.getByLabelText('Message')).toHaveValue('help me')
})

test('notes autosave (debounced) and stay in sync with the notebook', async () => {
  const db = fakeApi()
  const u = start('/problems/1')
  await u.click(await screen.findByRole('button', { name: 'Notes' }))
  await u.type(await screen.findByLabelText('Note'), 'use a hashmap')
  expect(db.calls.filter((c) => c.startsWith('PUT'))).toHaveLength(0)
  await screen.findByText('Saved', {}, { timeout: 3000 })
  expect(db.calls.filter((c) => c.startsWith('PUT'))).toHaveLength(1)

  await u.click(nav('My Notebook'))
  await u.click(await screen.findByRole('button', { name: /use a hashmap/ }))
  const editor = await screen.findByLabelText('Note')
  expect(editor).toHaveValue('use a hashmap')
  await u.type(editor, ' + complement')
  await waitFor(() => expect(db.note).toBe('use a hashmap + complement'), { timeout: 3000 })

  await u.click(screen.getByRole('link', { name: 'Go to problem' }))
  await u.click(await screen.findByRole('button', { name: 'Notes' }))
  expect(await screen.findByLabelText('Note')).toHaveValue('use a hashmap + complement')
})

test('closing the panel before the debounce still saves', async () => {
  const db = fakeApi()
  const u = start('/problems/1')
  await u.click(await screen.findByRole('button', { name: 'Notes' }))
  await u.type(await screen.findByLabelText('Note'), 'quick')
  await u.click(screen.getByRole('button', { name: 'Close panel' }))
  await waitFor(() => expect(db.note).toBe('quick'))
})

test('save failure shows an error state', async () => {
  fakeApi({ 'PUT /problems/1/note': fail(500, 'Database unavailable') })
  const u = start('/problems/1')
  await u.click(await screen.findByRole('button', { name: 'Notes' }))
  await u.type(await screen.findByLabelText('Note'), 'x')
  expect(await screen.findByText('Error saving', {}, { timeout: 3000 })).toBeInTheDocument()
})

test('notebook search and AI revision', async () => {
  const db = fakeApi()
  db.note = 'sliding idea'
  const u = start('/notebook')
  await screen.findByRole('button', { name: /sliding idea/ })
  await u.type(screen.getByLabelText('Search notes'), 'nothing')
  expect(await screen.findByText('No notes match.')).toBeInTheDocument()
  await u.clear(screen.getByLabelText('Search notes'))
  await u.click(await screen.findByRole('button', { name: /sliding idea/ }))
  const summarize = await screen.findByRole('button', { name: 'Summarize My Notes' })
  await waitFor(() => expect(summarize).toBeEnabled())
  await u.click(summarize)
  expect(await screen.findByText('Summary of: sliding idea')).toBeInTheDocument()
})

test('teaching conversation; no voice button without browser support', async () => {
  fakeApi()
  const u = start('/problems/1')
  await u.click(await screen.findByRole('button', { name: 'Teach AI' }))
  await u.click(await screen.findByRole('button', { name: 'Start teaching session' }))
  expect(await screen.findByText('Why a HashMap?')).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: /Speak/ })).not.toBeInTheDocument()
  await u.type(screen.getByLabelText('Message'), 'lookup is constant time')
  await u.click(screen.getByRole('button', { name: 'Send' }))
  expect(await screen.findByText('What about duplicates?')).toBeInTheDocument()
})

test('page load failure offers retry', async () => {
  fakeApi({ 'GET /dashboard': fail(500, 'Server exploded') })
  start('/')
  expect(await screen.findByRole('alert')).toHaveTextContent('Server exploded')
  expect(screen.getByRole('button', { name: 'Retry' })).toBeInTheDocument()
})

test('a failed save keeps the text when the note is reopened', async () => {
  fakeApi({ 'PUT /problems/1/note': fail(500, 'Database unavailable') })
  const u = start('/problems/1')
  await u.click(await screen.findByRole('button', { name: 'Notes' }))
  await u.type(await screen.findByLabelText('Note'), 'precious')
  await screen.findByText('Error saving', {}, { timeout: 3000 })
  await u.click(screen.getByRole('button', { name: 'Close panel' }))
  await u.click(screen.getByRole('button', { name: 'Notes' }))
  expect(await screen.findByLabelText('Note')).toHaveValue('precious')
})

function fakeSpeech() {
  const made = []
  class Recognition {
    constructor() { made.push(this); this.start = vi.fn(); this.abort = vi.fn(); this.stop = vi.fn(() => this.onend?.()) }
  }
  const synth = { speak: vi.fn(), cancel: vi.fn() }
  vi.stubGlobal('SpeechRecognition', Recognition)
  vi.stubGlobal('speechSynthesis', synth)
  vi.stubGlobal('SpeechSynthesisUtterance', class { constructor(text) { this.text = text } })
  return { made, synth }
}

const teach = async () => {
  fakeApi()
  const u = start('/problems/1')
  await u.click(await screen.findByRole('button', { name: 'Teach AI' }))
  await u.click(await screen.findByRole('button', { name: 'Start teaching session' }))
  await screen.findByText('Why a HashMap?')
  return u
}

test('voice input: start, transcript, stop, denied permission', async () => {
  const { made } = fakeSpeech()
  const u = await teach()
  await u.click(screen.getByRole('button', { name: /Speak/ }))
  expect(made[0].start).toHaveBeenCalled()
  act(() => made[0].onresult({ resultIndex: 0, results: [[{ transcript: 'spoken words' }]] }))
  expect(screen.getByLabelText('Message')).toHaveValue('spoken words')
  await u.click(screen.getByRole('button', { name: /Stop/ }))
  expect(made[0].stop).toHaveBeenCalled()
  await u.click(screen.getByRole('button', { name: /Speak/ }))
  act(() => made[1].onerror({ error: 'not-allowed' }))
  expect(screen.getByRole('alert')).toHaveTextContent('permission was denied')
})

test('sending stops the microphone; spoken replies can be turned on and off', async () => {
  const { made, synth } = fakeSpeech()
  const u = await teach()
  await u.click(screen.getByRole('button', { name: 'Read replies aloud' }))
  expect(synth.speak.mock.calls.at(-1)[0].text).toBe('Why a HashMap?')
  await u.click(screen.getByRole('button', { name: /Speak/ }))
  await u.type(screen.getByLabelText('Message'), 'constant lookup')
  await u.click(screen.getByRole('button', { name: 'Send' }))
  await screen.findByText('What about duplicates?')
  expect(made[0].abort).toHaveBeenCalled()
  expect(synth.speak.mock.calls.at(-1)[0].text).toBe('What about duplicates?')
  await u.click(screen.getByRole('button', { name: 'Turn off spoken replies' }))
  expect(synth.cancel).toHaveBeenCalled()
})

test('mock assessments and replies are visibly distinct from Gemini ones', () => {
  const scores = { conceptual: 1, approach: 0, optimization: 0, time_complexity: 0, space_complexity: 0, edge_cases: 0, clarity: 0 }
  render(<Assessment a={{ is_mock: true, readiness: 'Not evaluated (mock demo)', scores, strengths: [], weaknesses: [], revision: [] }} />)
  expect(screen.getByText(/Keyword-based demonstration/)).toBeInTheDocument()
  expect(screen.queryByText('1/5')).not.toBeInTheDocument()
})

test('voice errors are explained and typing still works', async () => {
  const { made, synth } = fakeSpeech()
  const u = await teach()
  await u.click(screen.getByRole('button', { name: 'Read replies aloud' }))
  act(() => synth.speak.mock.calls.at(-1)[0].onerror({ error: 'synthesis-failed' }))
  expect(screen.getByRole('alert')).toHaveTextContent('Could not read the reply aloud')
  vi.stubGlobal('isSecureContext', false)
  await u.click(screen.getByRole('button', { name: /Speak/ }))
  expect(made).toHaveLength(0)
  expect(screen.getByRole('alert')).toHaveTextContent('https or localhost')
  await u.type(screen.getByLabelText('Message'), 'typed instead')
  expect(screen.getByRole('button', { name: 'Send' })).toBeEnabled()
})

test('workspace says code execution is unsupported', async () => {
  fakeApi()
  start('/problems/1')
  expect(await screen.findByText(/Code execution is not supported/)).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: /^Run/ })).not.toBeInTheDocument()
})

test('demo mode is clearly labelled and first-time guidance is shown', async () => {
  fakeApi()
  const u = start('/login', false)
  await u.click(await screen.findByRole('button', { name: 'Try the demo' }))
  expect(await screen.findByRole('note')).toHaveTextContent('sample data')
  expect(await screen.findByRole('region', { name: 'Getting started' })).toBeInTheDocument()
})

test('a real account shows no demo banner; a server outage is explained', async () => {
  fakeApi({ 'GET /dashboard': () => new Response('', { status: 500 }) })
  start('/')
  expect(await screen.findByRole('alert')).toHaveTextContent('server is not responding')
  expect(screen.queryByText(/Demo account/)).not.toBeInTheDocument()
})

test('sidebar collapses, expands and is remembered', async () => {
  fakeApi()
  const u = start('/')
  await u.click(await screen.findByRole('button', { name: 'Collapse sidebar' }))
  expect(localStorage.getItem('ll_sidebar')).toBe('1')
  expect(nav('Coding Problems')).toBeInTheDocument()
  await u.click(screen.getByRole('button', { name: 'Expand sidebar' }))
  expect(localStorage.getItem('ll_sidebar')).toBe('0')
})

test('each of the three tools opens beside the problem and editor', async () => {
  fakeApi()
  const u = start('/problems/1')
  await screen.findByRole('navigation', { name: 'Problem tools' })
  for (const name of ['AI Mentor', 'Notes', 'Teach AI']) {
    await u.click(screen.getByRole('button', { name }))
    expect(screen.getByRole('complementary', { name })).toBeInTheDocument()
    expect(screen.getByText('Find two numbers.')).toBeInTheDocument()
    expect(await screen.findByLabelText('Code editor')).toBeInTheDocument()
  }
  expect(screen.queryByRole('button', { name: /^(Run|Submit)$/ })).not.toBeInTheDocument()
})

test('a missing Gemini key is explained in the tool panel', async () => {
  fakeApi({ 'GET /problems/1/mentor': () => ({ messages: [], mock: false, configured: false }) })
  const u = start('/problems/1')
  await u.click(await screen.findByRole('button', { name: 'AI Mentor' }))
  expect(await screen.findByRole('note')).toHaveTextContent('GEMINI_API_KEY')
})
