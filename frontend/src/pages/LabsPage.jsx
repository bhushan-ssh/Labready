import { Link } from 'react-router'
import LoadState from '../LoadState.jsx'
import PageHead from '../PageHead.jsx'
import { useApi } from '../useApi.js'

function MiniMap({ seats }) {
  return (
    <div className="mini-map" aria-hidden="true">
      {seats.map(({ row, column, condition }) => (
        <span
          key={`${row}-${column}`}
          className={condition}
          style={{ gridRow: row, gridColumn: column }}
        />
      ))}
    </div>
  )
}

function Lab({ lab }) {
  const { working, partial, unusable } = lab.counts
  return (
    <li>
      <Link to={`/labs/${lab.id}`} className="lab">
        <div className="lab-text">
          <h2>{lab.name}</h2>
          {lab.location && <p className="muted">{lab.location}</p>}
          <p className="lab-count">
            <strong>{working}</strong> of {working + partial + unusable} PCs working
          </p>
          <p className="muted">
            {partial + unusable === 0
              ? 'No known problems'
              : `${unusable} unusable, ${partial} partly working`}
          </p>
        </div>
        <MiniMap seats={lab.seats} />
      </Link>
    </li>
  )
}

export default function LabsPage() {
  const { data: labs, error, reload } = useApi('/labs/')
  if (!labs) return <LoadState error={error} onRetry={reload} />

  return (
    <>
      <PageHead title="Which PCs work right now?">
        <p>Found a broken one? Scan the QR code on that PC to report it. No account needed.</p>
      </PageHead>
      {labs.length === 0 ? (
        <p className="empty">No labs have been added yet.</p>
      ) : (
        <ul className="labs">
          {labs.map((lab) => (
            <Lab key={lab.id} lab={lab} />
          ))}
        </ul>
      )}
    </>
  )
}
