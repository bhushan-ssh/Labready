import { Link } from 'react-router'
import { CATEGORIES, OPEN_STATUSES, STATUSES, formatDate } from './labels.js'

/** One problem. Names and history only appear when the API includes them. */
export default function IssueCard({ issue, showComputer = false, children }) {
  const { computer } = issue
  return (
    <li className="issue">
      <div className="title-row">
        <h3>
          {showComputer && (
            <>
              <Link to={`/pc/${computer.qr_token}`}>
                {computer.lab}, {computer.label}
              </Link>
              {': '}
            </>
          )}
          {CATEGORIES[issue.category]}
        </h3>
        <span className={`tag ${issue.status}`}>{STATUSES[issue.status]}</span>
      </div>
      {issue.description && <p className="user-text">{issue.description}</p>}
      <p className="muted">
        {formatDate(issue.created_at)}
        {'reported_by' in issue && ` · Reported by ${issue.reported_by ?? 'QR scan'}`}
        {issue.also_affected > 0 && ` · ${issue.also_affected} more had this`}
        {issue.assigned_to && ` · Assigned to ${issue.assigned_to}`}
      </p>
      {issue.needed_at && OPEN_STATUSES.includes(issue.status) && (
        <p className="needed">
          <strong>Needed for a practical:</strong> {formatDate(issue.needed_at)}
        </p>
      )}
      {issue.updates && (
        <details>
          <summary>History</summary>
          <ol className="history">
            {issue.updates.map((update, index) => (
              <li key={index}>
                <strong>{STATUSES[update.new_status]}</strong>{' '}
                <span className="muted">
                  {formatDate(update.created_at)}
                  {'changed_by' in update && ` by ${update.changed_by ?? 'QR scan'}`}
                </span>
                {update.note && <p className="user-text">{update.note}</p>}
              </li>
            ))}
          </ol>
        </details>
      )}
      {children}
    </li>
  )
}
