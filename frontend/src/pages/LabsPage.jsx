import { Link } from 'react-router'
import LoadState from '../LoadState.jsx'
import { useApi } from '../useApi.js'

export default function LabsPage() {
  const { data: labs, error, reload } = useApi('/labs/')
  if (!labs) return <LoadState error={error} onRetry={reload} />

  return (
    <>
      <h1>Labs</h1>
      {labs.length === 0 && <p className="muted">No labs have been added yet.</p>}
      <ul className="lab-list">
        {labs.map(({ id, name, location, counts }) => {
          const total = counts.working + counts.partial + counts.unusable
          return (
            <li key={id}>
              <Link to={`/labs/${id}`} className="card lab-card">
                <h2>{name}</h2>
                {location && <p className="muted">{location}</p>}
                <p>
                  <strong className="big">{counts.working}</strong> of {total} PCs working
                </p>
                <div className="bar" aria-hidden="true">
                  {Object.entries(counts).map(([condition, count]) => (
                    <span key={condition} className={condition} style={{ flexGrow: count }} />
                  ))}
                </div>
                <p className="muted">
                  {counts.partial} partly working, {counts.unusable} unusable
                </p>
              </Link>
            </li>
          )
        })}
      </ul>
    </>
  )
}
