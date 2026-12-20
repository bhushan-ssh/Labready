import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import StaffActions from './StaffActions.jsx'

vi.mock('./auth.jsx', () => ({ useAuth: () => ({ user: { id: 1 } }) }))

const staff = [
  { id: 1, username: 'me' },
  { id: 2, username: 'ravi' },
]

function show(status) {
  const send = vi.fn()
  const issue = { id: 7, status, computer: { label: 'PC-01' } }
  render(<StaffActions issue={issue} staff={staff} busy={false} send={send} />)
  return send
}

test('a reported problem can be assigned to me', async () => {
  const send = show('reported')
  await userEvent.click(screen.getByRole('button', { name: 'Assign to me' }))
  expect(send).toHaveBeenCalledWith(
    '/issues/7/status/',
    { status: 'assigned', assigned_to: 1 },
    'PC-01: assigned to you.',
  )
})

test('a reported problem can be assigned to someone else', async () => {
  const send = show('reported')
  await userEvent.selectOptions(screen.getByRole('combobox'), 'ravi')
  await userEvent.click(screen.getByRole('button', { name: 'Assign' }))
  expect(send.mock.calls[0][1]).toEqual({ status: 'assigned', assigned_to: 2 })
})

test('finishing a repair sends the note', async () => {
  const send = show('in_progress')
  await userEvent.type(screen.getByRole('textbox'), ' New cable ')
  await userEvent.click(screen.getByRole('button', { name: 'Mark as fixed' }))
  expect(send.mock.calls[0][1]).toEqual({ status: 'fixed', note: 'New cable' })
})

test('a fixed problem has no staff buttons', () => {
  show('fixed')
  expect(screen.queryAllByRole('button')).toHaveLength(0)
})
