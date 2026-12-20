import { Link, useParams } from 'react-router'
import { useAuth } from '../auth.jsx'
import { CONDITIONS } from '../labels.js'
import LoadState from '../LoadState.jsx'
import Monitor from '../Monitor.jsx'
import PageHead from '../PageHead.jsx'
import { useApi } from '../useApi.js'

function Seat({ computer }) {
  const { qr_token, label, condition } = computer
  const content = (
    <>
      <Monitor condition={condition} />
      <span>{label}</span>
      <span className="sr-only">{CONDITIONS[condition].label}</span>
    </>
  )
  // Only staff get links here. Everyone else opens a PC by scanning its code.
  return qr_token ? (
    <Link to={`/pc/${qr_token}`} className="seat">
      {content}
    </Link>
  ) : (
    <div className="seat">{content}</div>
  )
}

export default function LabMapPage() {
  const { labId } = useParams()
  const { user } = useAuth()
  const { data: lab, error, reload } = useApi(`/labs/${labId}/`)
  if (!lab) return <LoadState error={error} onRetry={reload} />

  return (
    <>
      <PageHead
        title={lab.name}
        back={{ to: '/', label: 'All labs' }}
        aside={
          <>
            {user?.is_lab_staff && (
              <Link to={`/labs/${lab.id}/qr`} className="button">
                Print QR codes
              </Link>
            )}
            <button type="button" className="button" onClick={reload}>
              Refresh
            </button>
          </>
        }
      >
        {lab.location && <p>{lab.location}</p>}
      </PageHead>
      <ul className="legend">
        {Object.entries(CONDITIONS).map(([key, { label }]) => (
          <li key={key}>
            <Monitor condition={key} />
            <span>
              <strong>{lab.counts[key]}</strong> {label.toLowerCase()}
            </span>
          </li>
        ))}
      </ul>
      {lab.computers.length === 0 ? (
        <p className="empty">No PCs have been added to this lab yet.</p>
      ) : (
        <div className="map-scroll" tabIndex="0" role="group" aria-label={`Map of ${lab.name}`}>
          <ul className="map">
            {lab.computers.map((computer) => (
              <li
                key={computer.label}
                style={{ gridRow: computer.row, gridColumn: computer.column }}
              >
                <Seat computer={computer} />
              </li>
            ))}
          </ul>
        </div>
      )}
      <p className="muted">
        {user?.is_lab_staff
          ? 'Select a PC to see its problems and history.'
          : 'To report a problem, scan the QR code on that PC.'}
      </p>
    </>
  )
}
