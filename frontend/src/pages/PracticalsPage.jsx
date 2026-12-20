import { useState } from 'react'
import { Link } from 'react-router'
import { remove } from '../api.js'
import { formatDate } from '../labels.js'
import LoadState from '../LoadState.jsx'
import Message from '../Message.jsx'
import Monitor from '../Monitor.jsx'
import PageHead from '../PageHead.jsx'
import { useApi } from '../useApi.js'
import { useSend } from '../useSend.js'

const EMPTY = { title: '', lab: '', starts_at: '', students: '' }

function PracticalForm({ busy, send }) {
  const { data: labs, error, reload } = useApi('/labs/')
  const [values, setValues] = useState(EMPTY)
  const set = (event) => setValues({ ...values, [event.target.name]: event.target.value })

  async function handleSubmit(event) {
    event.preventDefault()
    const sent = await send(
      '/practicals/',
      // The browser's local time becomes an exact moment before it is sent.
      { ...values, starts_at: new Date(values.starts_at).toISOString() },
      `${values.title} added.`,
    )
    if (sent) setValues(EMPTY)
  }

  if (!labs) return <LoadState error={error} onRetry={reload} />
  return (
    <form className="panel stack" onSubmit={handleSubmit}>
      <h2>Add a practical</h2>
      <div className="filters">
        <label>
          Name
          <input name="title" maxLength="100" value={values.title} onChange={set} required />
        </label>
        <label>
          Lab
          <select name="lab" value={values.lab} onChange={set} required>
            <option value="">Choose a lab</option>
            {labs.map(({ id, name }) => (
              <option key={id} value={id}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Date and time
          <input
            name="starts_at"
            type="datetime-local"
            value={values.starts_at}
            onChange={set}
            required
          />
        </label>
        <label>
          Students
          <input
            name="students"
            type="number"
            min="1"
            max="500"
            value={values.students}
            onChange={set}
            required
          />
        </label>
      </div>
      <div>
        <button className="button primary" disabled={busy}>
          Add practical
        </button>
      </div>
    </form>
  )
}

function Practical({ practical, children }) {
  const { title, lab, lab_name, starts_at, students, working, to_fix } = practical
  const short = Math.max(0, students - working)
  return (
    <li className="practical">
      <div className={`readiness ${short ? 'unusable' : 'working'}`}>
        <strong>{short || '✓'}</strong>
        <span>{short ? `${short === 1 ? 'PC' : 'PCs'} short` : 'Enough PCs'}</span>
      </div>
      <div className="stack">
        <h2>{title}</h2>
        <p>
          {formatDate(starts_at)} in <Link to={`/labs/${lab}`}>{lab_name}</Link>
        </p>
        <p>
          <strong>{working}</strong> PCs working for <strong>{students}</strong> students
        </p>
        {to_fix.length > 0 && (
          <ul className="to-fix" aria-label="PCs to fix">
            {to_fix.map(({ qr_token, label, condition }) => (
              <li key={qr_token}>
                <Link to={`/pc/${qr_token}`} className="seat">
                  <Monitor condition={condition} />
                  <span>{label}</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
      {children}
    </li>
  )
}

export default function PracticalsPage() {
  const { data: practicals, error, reload } = useApi('/practicals/')
  const { run, send, busy, message } = useSend(reload)

  function handleRemove({ id, title }) {
    if (window.confirm(`Remove "${title}"?`)) {
      run(() => remove(`/practicals/${id}/`), `${title} removed.`)
    }
  }

  return (
    <>
      <PageHead title="Upcoming practicals">
        <p>See whether each lab has enough working PCs before the class starts.</p>
      </PageHead>
      <Message message={message} />
      <PracticalForm busy={busy} send={send} />
      {!practicals && <LoadState error={error} onRetry={reload} />}
      {practicals?.length === 0 && <p className="empty">No practicals are planned.</p>}
      <ul className="practicals">
        {practicals?.map((practical) => (
          <Practical key={practical.id} practical={practical}>
            <button
              type="button"
              className="button"
              disabled={busy}
              onClick={() => handleRemove(practical)}
            >
              Remove
            </button>
          </Practical>
        ))}
      </ul>
    </>
  )
}
