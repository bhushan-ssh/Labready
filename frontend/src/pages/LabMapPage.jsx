import { Link, useParams } from 'react-router'
import { useAuth } from '../auth.jsx'
import LoadState from '../LoadState.jsx'
import { CONDITIONS } from '../labels.js'
import { useApi } from '../useApi.js'

export default function LabMapPage() {
  const { labId } = useParams()
  const { user } = useAuth()
  const { data: lab, error, reload } = useApi(`/labs/${labId}/`)
  if (!lab) return <LoadState error={error} onRetry={reload} />

  return (
    <>
      <Link to="/">← All labs</Link>
      <div className="title-row">
        <h1>{lab.name}</h1>
        <div className="actions inline">
          {user.is_lab_staff && <Link to={`/labs/${lab.id}/qr`}>Print QR codes</Link>}
          <button type="button" className="button" onClick={reload}>
            Refresh
          </button>
        </div>
      </div>
      <ul className="legend">
        {Object.entries(CONDITIONS).map(([key, { label, symbol }]) => (
          <li key={key}>
            <span className={`dot ${key}`} aria-hidden="true">
              {symbol}
            </span>
            {label}: <strong>{lab.counts[key]}</strong>
          </li>
        ))}
      </ul>
      {lab.computers.length === 0 ? (
        <p className="muted">No PCs have been added to this lab yet.</p>
      ) : (
        <div className="map-scroll">
          <ul className="map">
            {lab.computers.map(({ qr_token, label, row, column, condition }) => (
              <li key={qr_token} style={{ gridRow: row, gridColumn: column }}>
                <Link
                  to={`/pc/${qr_token}`}
                  className={`seat ${condition}`}
                  aria-label={`${label}, ${CONDITIONS[condition].label}`}
                >
                  <span className="symbol">{CONDITIONS[condition].symbol}</span>
                  {label}
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}
      <p className="muted">Select a PC to see its problems or report a new one.</p>
    </>
  )
}
