import { useState } from 'react'
import { Link, useParams } from 'react-router'
import { post } from '../api.js'
import { CATEGORIES, CONDITIONS, STATUSES, formatDate } from '../labels.js'
import LoadState from '../LoadState.jsx'
import { useApi } from '../useApi.js'

function Issue({ issue, children }) {
  return (
    <li className="card">
      <div className="title-row">
        <h3>{CATEGORIES[issue.category]}</h3>
        <span className={`tag ${issue.status}`}>{STATUSES[issue.status]}</span>
      </div>
      {issue.description && <p className="user-text">{issue.description}</p>}
      <p className="muted">
        {formatDate(issue.created_at)}
        {issue.also_affected > 0 && ` · ${issue.also_affected} more had this`}
      </p>
      {children}
    </li>
  )
}

function ReportForm({ openCategories, busy, onReport }) {
  const [category, setCategory] = useState('')
  const [description, setDescription] = useState('')
  const alreadyOpen = category !== 'other' && openCategories.has(category)

  async function handleSubmit(event) {
    event.preventDefault()
    // An existing issue keeps its own description.
    const sent = await onReport(category, alreadyOpen ? '' : description.trim())
    if (sent) {
      setCategory('')
      setDescription('')
    }
  }

  return (
    <form className="card stack" onSubmit={handleSubmit}>
      <fieldset disabled={busy}>
        <legend>What's wrong with this PC?</legend>
        <div className="choices">
          {Object.entries(CATEGORIES).map(([value, label]) => (
            <label key={value} className="choice">
              <input
                type="radio"
                name="category"
                value={value}
                checked={category === value}
                onChange={() => setCategory(value)}
                required
              />
              {label}
            </label>
          ))}
        </div>
      </fieldset>
      {category && !alreadyOpen && (
        <label>
          Details {category === 'other' ? '' : '(optional)'}
          <textarea
            rows="3"
            maxLength="1000"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            required={category === 'other'}
            aria-describedby="details-hint"
          />
          <small id="details-hint" className="muted">
            Never write a password here.
          </small>
        </label>
      )}
      <button className="button primary" disabled={busy || !category}>
        {alreadyOpen ? 'I have this too' : 'Report problem'}
      </button>
    </form>
  )
}

function ComputerDetails({ qrToken }) {
  const { data: pc, error, reload } = useApi(`/computers/${qrToken}/`)
  const [message, setMessage] = useState(null)
  const [busy, setBusy] = useState(false)
  if (!pc) return <LoadState error={error} onRetry={reload} />

  async function send(path, body, success) {
    setBusy(true)
    setMessage(null)
    try {
      await post(path, body)
      setMessage({ type: 'good', text: success })
      return true
    } catch (err) {
      setMessage({ type: 'bad', text: err.message })
      return false
    } finally {
      setBusy(false)
      reload() // Someone else may have changed this PC too.
    }
  }

  const changeStatus = (issue, status, success) =>
    send(`/issues/${issue.id}/status/`, { status }, success)

  return (
    <>
      <Link to={`/labs/${pc.lab.id}`}>← {pc.lab.name}</Link>
      <div className="title-row">
        <h1>{pc.label}</h1>
        <span className={`tag ${pc.condition}`}>
          {CONDITIONS[pc.condition].symbol} {CONDITIONS[pc.condition].label}
        </span>
      </div>
      <div role="status">
        {message && <p className={`notice ${message.type}`}>{message.text}</p>}
      </div>

      {pc.open_issues.length > 0 && (
        <section>
          <h2>Open problems</h2>
          <ul className="stack">
            {pc.open_issues.map((issue) => (
              <Issue key={issue.id} issue={issue} />
            ))}
          </ul>
        </section>
      )}

      <section>
        <h2>Report a problem</h2>
        <ReportForm
          openCategories={new Set(pc.open_issues.map((issue) => issue.category))}
          busy={busy}
          onReport={(category, description) =>
            send(
              '/issues/',
              { computer: qrToken, category, description },
              'Thanks, the lab staff can see this problem now.',
            )
          }
        />
      </section>

      {pc.past_issues.length > 0 && (
        <section>
          <h2>Past problems</h2>
          <ul className="stack">
            {pc.past_issues.map((issue) => (
              <Issue key={issue.id} issue={issue}>
                {issue.status === 'fixed' && (
                  <div className="actions">
                    <button
                      type="button"
                      className="button"
                      disabled={busy}
                      onClick={() => changeStatus(issue, 'confirmed', 'Thanks for checking.')}
                    >
                      It works now
                    </button>
                    <button
                      type="button"
                      className="button"
                      disabled={busy}
                      onClick={() => changeStatus(issue, 'reported', 'The problem is open again.')}
                    >
                      Still broken
                    </button>
                  </div>
                )}
              </Issue>
            ))}
          </ul>
        </section>
      )}
    </>
  )
}

export default function ComputerPage() {
  const { qrToken } = useParams()
  // The key clears messages and form choices when moving to another PC.
  return <ComputerDetails key={qrToken} qrToken={qrToken} />
}
