import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App.jsx'
import { AuthProvider } from './auth.jsx'

const STUDENT = { id: 1, username: 'asha', first_name: '', is_lab_staff: false }
const ASSISTANT = { ...STUDENT, username: 'ravi', is_lab_staff: true }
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
      if (url === '/api/auth/login/') current = STUDENT
      return reply(current)
    }
    if (!current) return reply({ detail: 'Authentication credentials were not provided.' }, 403)
    if (url === '/api/auth/me/') return reply(current)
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

test('a scanned PC opens after logging in', async () => {
  const posts = startApp('/pc/abc')
  await userEvent.type(await screen.findByLabelText('Username'), 'asha')
  await userEvent.type(screen.getByLabelText('Password'), 'example')
  await userEvent.click(screen.getByRole('button', { name: 'Log in' }))
  await screen.findByRole('heading', { name: 'PC-07' })
  expect(posts[0].headers['X-CSRFToken']).toBe('test-token')
})

test('a problem that is already open becomes "I have this too"', async () => {
  const posts = startApp('/pc/abc', STUDENT)
  await userEvent.click(await screen.findByRole('radio', { name: 'No internet' }))
  await userEvent.click(screen.getByRole('button', { name: 'I have this too' }))
  await screen.findByText(/lab staff can see this problem/)
  expect(posts[0].body).toEqual({ computer: 'abc', category: 'no_internet', description: '' })
})

test('"Something else" needs a description', async () => {
  startApp('/pc/abc', STUDENT)
  await userEvent.click(await screen.findByRole('radio', { name: 'Something else' }))
  expect(screen.getByRole('textbox').required).toBe(true)
})

test('only staff see repair pages and buttons', async () => {
  startApp('/pc/abc', STUDENT)
  await screen.findByRole('heading', { name: 'PC-07' })
  expect(screen.queryByRole('link', { name: 'Problems' })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Assign to me' })).toBeNull()
})

test('staff can repair from the PC page', async () => {
  startApp('/pc/abc', ASSISTANT)
  await screen.findByRole('button', { name: 'Assign to me' })
  expect(screen.getByRole('link', { name: 'Problems' })).toBeTruthy()
})
