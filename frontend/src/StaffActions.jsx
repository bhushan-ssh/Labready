import { useState } from 'react'
import { useAuth } from './auth.jsx'

/** The next repair step for one problem. The API checks these rules again. */
export default function StaffActions({ issue, staff, busy, send }) {
  const { user } = useAuth()
  const [assignee, setAssignee] = useState('')
  const [note, setNote] = useState('')
  const others = (staff ?? []).filter((person) => person.id !== user.id)

  const move = (status, success, extra = {}) =>
    send(`/issues/${issue.id}/status/`, { status, ...extra }, `${issue.computer.label}: ${success}`)

  if (issue.status === 'reported') {
    return (
      <div className="actions">
        <button
          type="button"
          className="button"
          disabled={busy}
          onClick={() => move('assigned', 'assigned to you.', { assigned_to: user.id })}
        >
          Assign to me
        </button>
        {others.length > 0 && (
          <form
            className="actions inline"
            onSubmit={(event) => {
              event.preventDefault()
              const person = others.find(({ id }) => String(id) === assignee)
              move('assigned', `assigned to ${person.username}.`, { assigned_to: person.id })
            }}
          >
            <select
              aria-label="Assign to someone else"
              value={assignee}
              onChange={(event) => setAssignee(event.target.value)}
              required
            >
              <option value="">Someone else…</option>
              {others.map((person) => (
                <option key={person.id} value={person.id}>
                  {person.username}
                </option>
              ))}
            </select>
            <button className="button" disabled={busy || !assignee}>
              Assign
            </button>
          </form>
        )}
      </div>
    )
  }

  if (issue.status === 'assigned') {
    return (
      <div className="actions">
        <button
          type="button"
          className="button"
          disabled={busy}
          onClick={() => move('in_progress', 'repair started.')}
        >
          Start fixing
        </button>
      </div>
    )
  }

  if (issue.status === 'in_progress') {
    return (
      <form
        className="actions"
        onSubmit={(event) => {
          event.preventDefault()
          move('fixed', 'marked as fixed.', { note: note.trim() })
        }}
      >
        <label className="grow">
          What did you do? (optional)
          <input
            value={note}
            maxLength="1000"
            onChange={(event) => setNote(event.target.value)}
            aria-describedby={`note-hint-${issue.id}`}
          />
          <small id={`note-hint-${issue.id}`} className="muted">
            Students can see this. Never write a password here.
          </small>
        </label>
        <button className="button primary" disabled={busy}>
          Mark as fixed
        </button>
      </form>
    )
  }

  return null
}
