import { Link, Navigate, useParams } from 'react-router'
import { useAuth } from '../auth.jsx'
import LoadState from '../LoadState.jsx'
import QrCode from '../QrCode.jsx'
import { useApi } from '../useApi.js'

function QrCodes() {
  const { labId } = useParams()
  const { data: lab, error, reload } = useApi(`/labs/${labId}/qr-codes/`)
  if (!lab) return <LoadState error={error} onRetry={reload} />
  const localOnly = /^https?:\/\/(localhost|127\.0\.0\.1)(:|$)/.test(lab.site)

  return (
    <>
      <Link to={`/labs/${lab.id}`} className="no-print">
        ← {lab.name}
      </Link>
      <div className="title-row no-print">
        <h1>QR codes for {lab.name}</h1>
        <button type="button" className="button primary" onClick={() => window.print()}>
          Print
        </button>
      </div>
      {localOnly && (
        <p className="notice partial no-print">
          These codes point to {lab.site}, which only opens on this computer. Put LabReady online
          before printing codes for the lab.
        </p>
      )}
      <ul className="qr-sheet">
        {lab.codes.map(({ label, url, modules }) => (
          <li key={url}>
            <strong>
              {lab.name}, {label}
            </strong>
            <QrCode modules={modules} label={`QR code for ${label}`} />
            <span>PC not working? Scan to report it.</span>
          </li>
        ))}
      </ul>
    </>
  )
}

export default function QrCodesPage() {
  const { user } = useAuth()
  return user.is_lab_staff ? <QrCodes /> : <Navigate to="/" replace />
}
