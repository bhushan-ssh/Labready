import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App.jsx'
import { AuthProvider } from './auth.jsx'

const ASSISTANT = { id: 1, username: 'ravi', first_name: '', is_lab_staff: true }
const PC = {
  qr_token: 'abc',
  label: 'PC-07',
  condition: 'partial',
  lab: { id: 1, name: 'Lab 1' },
  open_issues: [
    {
      id: 5,
      category: 'no_internet',
      status: 'reported',
      also_affected: 0,
      created_at: '2026-12-20T10:00:00Z',
      computer: { qr_token: 'abc', label: 'PC-07', lab: 'Lab 1' },
    },
  ],
  past_issues: [],
}

/** A small stand-in for Django. `user` is who is logged in at the start. */
function startApp(path, user = null) {
  let current = user
  const posts = []
  document.cookie = 'csrftoken=test-token'
  vi.stubGlobal('fetch', async (url, options = {}) => {
    const reply = (data, status = 200) => Response.json(data, { status })
    if (options.method === 'POST') {
      posts.push({ url, body: JSON.parse(options.body), headers: options.headers })
      if (url === '/api/auth/login/') current = ASSISTANT
      return reply(current)
    }
    if (url === '/api/auth/me/') return reply({ user: current })
    if (url.startsWith('/api/issues/')) return reply({ count: 0, results: [] })
    if (url === '/api/computers/abc/') return reply(PC)
    return reply([])
  })
  render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  )
  return posts
}

afterEach(() => vi.unstubAllGlobals())

test('a staff page opens after logging in', async () => {
  const posts = startApp('/issues?mine=true')
  await userEvent.type(await screen.findByLabelText('Username'), 'ravi')
  await userEvent.type(screen.getByLabelText('Password'), 'example')
  await userEvent.click(screen.getByRole('button', { name: 'Log in' }))
  await screen.findByRole('heading', { name: 'Problems' })
  expect(screen.getByRole('checkbox', { name: 'Assigned to me' }).checked).toBe(true)
  expect(posts[0].headers['X-CSRFToken']).toBe('test-token')
})

test('without logging in, an open problem becomes "I have this too"', async () => {
  const posts = startApp('/pc/abc')
  await userEvent.click(await screen.findByRole('radio', { name: 'No internet' }))
  await userEvent.click(screen.getByRole('button', { name: 'I have this too' }))
  await screen.findByText(/lab staff can see this problem/)
  expect(posts[0].body).toEqual({ computer: 'abc', category: 'no_internet', description: '' })
})

test('"Something else" needs a description', async () => {
  startApp('/pc/abc')
  await userEvent.click(await screen.findByRole('radio', { name: 'Something else' }))
  expect(screen.getByRole('textbox').required).toBe(true)
})

test('visitors do not see repair pages or buttons', async () => {
  startApp('/pc/abc')
  await screen.findByRole('heading', { name: 'PC-07' })
  expect(screen.queryByRole('link', { name: 'Problems' })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Assign to me' })).toBeNull()
})

test('staff can repair from the PC page but not report', async () => {
  startApp('/pc/abc', ASSISTANT)
  await screen.findByRole('button', { name: 'Assign to me' })
  expect(screen.getByRole('link', { name: 'Problems' })).toBeTruthy()
  expect(screen.queryByRole('radio')).toBeNull()
})
