import { useParams } from 'react-router'
import LoadState from '../LoadState.jsx'
import PageHead from '../PageHead.jsx'
import QrCode from '../QrCode.jsx'
import { useApi } from '../useApi.js'

export default function QrCodesPage() {
  const { labId } = useParams()
  const { data: lab, error, reload } = useApi(`/labs/${labId}/qr-codes/`)
  if (!lab) return <LoadState error={error} onRetry={reload} />
  const localOnly = /^https?:\/\/(localhost|127\.0\.0\.1)(:|$)/.test(lab.site)

  return (
    <>
      <PageHead
        title="QR codes"
        back={{ to: `/labs/${lab.id}`, label: lab.name }}
        aside={
          <button type="button" className="button" onClick={() => window.print()}>
            Print
          </button>
        }
      >
        <p>Print these and stick one on each PC.</p>
      </PageHead>
      {localOnly && (
        <p className="notice warn no-print">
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
            <span>PC not working? Scan to report it. No login needed.</span>
          </li>
        ))}
      </ul>
    </>
  )
}
