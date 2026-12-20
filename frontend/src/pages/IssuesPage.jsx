import { Navigate, useSearchParams } from 'react-router'
import { useAuth } from '../auth.jsx'
import IssueCard from '../IssueCard.jsx'
import { CATEGORIES, STATUSES } from '../labels.js'
import LoadState from '../LoadState.jsx'
import Message from '../Message.jsx'
import StaffActions from '../StaffActions.jsx'
import { useApi } from '../useApi.js'
import { useSend } from '../useSend.js'

function IssueList() {
  // Filters live in the URL, so refreshing or going back keeps them.
  const [params, setParams] = useSearchParams()
  const status = params.get('status') ?? 'open'
  const page = Number(params.get('page')) || 1

  const query = new URLSearchParams(params)
  if (status === 'all') query.delete('status')
  else query.set('status', status)

  const { data, error, reload } = useApi(`/issues/?${query}`)
  const { data: labs } = useApi('/labs/')
  const { data: staff } = useApi('/staff/')
  const { send, busy, message } = useSend(reload)

  function change(name, value) {
    const next = new URLSearchParams(params)
    if (value) next.set(name, value)
    else next.delete(name)
    if (name !== 'page') next.delete('page')
    setParams(next)
  }

  // Fixing the last problem on a page can leave that page empty.
  if (error?.status === 404 && page > 1) {
    const first = new URLSearchParams(params)
    first.delete('page')
    return <Navigate to={`/issues?${first}`} replace />
  }

  return (
    <>
      <div className="title-row">
        <h1>Problems</h1>
        <button type="button" className="button" onClick={reload}>
          Refresh
        </button>
      </div>
      <div className="filters">
        <label>
          Status
          <select value={status} onChange={(event) => change('status', event.target.value)}>
            <option value="open">All open</option>
            {Object.entries(STATUSES).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
            <option value="all">Everything</option>
          </select>
        </label>
        <label>
          Lab
          <select
            value={params.get('lab') ?? ''}
            onChange={(event) => change('lab', event.target.value)}
          >
            <option value="">All labs</option>
            {labs?.map(({ id, name }) => (
              <option key={id} value={id}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Problem
          <select
            value={params.get('category') ?? ''}
            onChange={(event) => change('category', event.target.value)}
          >
            <option value="">All problems</option>
            {Object.entries(CATEGORIES).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label className="choice">
          <input
            type="checkbox"
            checked={params.get('mine') === 'true'}
            onChange={(event) => change('mine', event.target.checked ? 'true' : '')}
          />
          Assigned to me
        </label>
      </div>
      <Message message={message} />

      {!data ? (
        <LoadState error={error} onRetry={reload} />
      ) : (
        <>
          <p className="muted">
            {data.count === 0
              ? 'No problems match these filters.'
              : `${data.count} ${data.count === 1 ? 'problem' : 'problems'}`}
          </p>
          <ul className="stack">
            {data.results.map((issue) => (
              <IssueCard key={issue.id} issue={issue} showComputer>
                <StaffActions issue={issue} staff={staff} busy={busy} send={send} />
              </IssueCard>
            ))}
          </ul>
          {(data.previous || data.next) && (
            <nav className="title-row" aria-label="Pages">
              <button
                type="button"
                className="button"
                disabled={!data.previous}
                onClick={() => change('page', String(page - 1))}
              >
                Previous
              </button>
              <span>Page {page}</span>
              <button
                type="button"
                className="button"
                disabled={!data.next}
                onClick={() => change('page', String(page + 1))}
              >
                Next
              </button>
            </nav>
          )}
        </>
      )}
    </>
  )
}

export default function IssuesPage() {
  const { user } = useAuth()
  return user.is_lab_staff ? <IssueList /> : <Navigate to="/" replace />
}
