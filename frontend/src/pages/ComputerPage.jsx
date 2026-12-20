import { useState } from 'react'
import { useParams } from 'react-router'
import { useAuth } from '../auth.jsx'
import IssueCard from '../IssueCard.jsx'
import { CATEGORIES, CONDITIONS } from '../labels.js'
import LoadState from '../LoadState.jsx'
import Message from '../Message.jsx'
import Monitor from '../Monitor.jsx'
import PageHead from '../PageHead.jsx'
import StaffActions from '../StaffActions.jsx'
import { useApi } from '../useApi.js'
import { useSend } from '../useSend.js'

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
    <form className="stack" onSubmit={handleSubmit}>
      <fieldset disabled={busy}>
        <legend className="sr-only">Type of problem</legend>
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
      <button className="button primary wide" disabled={busy || !category}>
        {alreadyOpen ? 'I have this too' : 'Report problem'}
      </button>
    </form>
  )
}

function ComputerDetails({ qrToken }) {
  const { user } = useAuth()
  const isStaff = user?.is_lab_staff
  const { data: pc, error, reload } = useApi(`/computers/${qrToken}/`)
  const { data: staff } = useApi(isStaff ? '/staff/' : null)
  const { send, busy, message } = useSend(reload)
  if (!pc) return <LoadState error={error} onRetry={reload} />

  const changeStatus = (issue, status, success) =>
    send(`/issues/${issue.id}/status/`, { status, computer: qrToken }, success)

  return (
    <>
      <PageHead
        title={pc.label}
        back={{ to: `/labs/${pc.lab.id}`, label: pc.lab.name }}
        aside={<Monitor condition={pc.condition} />}
      >
        <p className="condition">{CONDITIONS[pc.condition].label}</p>
      </PageHead>
      <Message message={message} />

      {isStaff && pc.open_issues.length === 0 && <p>No open problems on this PC.</p>}
      {pc.open_issues.length > 0 && (
        <section>
          <h2>Open problems</h2>
          <ul className="issues">
            {pc.open_issues.map((issue) => (
              <IssueCard key={issue.id} issue={issue}>
                {isStaff && (
                  <StaffActions issue={issue} staff={staff} busy={busy} send={send} />
                )}
              </IssueCard>
            ))}
          </ul>
        </section>
      )}

      {!isStaff && (
        <section>
          <h2>What's wrong with this PC?</h2>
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
      )}

      {pc.past_issues.length > 0 && (
        <section>
          <h2>Past problems</h2>
          <ul className="issues">
            {pc.past_issues.map((issue) => (
              <IssueCard key={issue.id} issue={issue}>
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
              </IssueCard>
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
