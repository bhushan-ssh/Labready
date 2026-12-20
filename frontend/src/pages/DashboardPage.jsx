import { Link, useSearchParams } from 'react-router'
import BarList from '../BarList.jsx'
import { CATEGORIES } from '../labels.js'
import LoadState from '../LoadState.jsx'
import PageHead from '../PageHead.jsx'
import { useApi } from '../useApi.js'

function formatHours(hours) {
  if (hours === null) return '–'
  if (hours < 1) return 'Under 1 hour'
  if (hours < 48) return `${hours} hours`
  return `${Math.round((hours / 24) * 10) / 10} days`
}

function Stat({ label, value, note }) {
  return (
    <div>
      <dt>{label}</dt>
      <dd className="stat">{value}</dd>
      {note && <dd className="muted">{note}</dd>}
    </div>
  )
}

export default function DashboardPage() {
  const [params, setParams] = useSearchParams()
  const days = params.get('days') ?? '30'
  const { data, error, reload } = useApi(`/stats/?days=${encodeURIComponent(days)}`)

  return (
    <>
      <PageHead
        title="Dashboard"
        aside={
          <label className="inline-label">
            Period
            <select value={days} onChange={(event) => setParams({ days: event.target.value })}>
              <option value="7">Last 7 days</option>
              <option value="30">Last 30 days</option>
              <option value="90">Last 90 days</option>
            </select>
          </label>
        }
      />
      {!data ? (
        <LoadState error={error} onRetry={reload} />
      ) : (
        <>
          <dl className="stats">
            <Stat
              label="Unusable PCs now"
              value={data.unusable_pcs}
              note={`of ${data.total_pcs} in all labs`}
            />
            <Stat label="Open problems now" value={data.open_problems} />
            <Stat label="Fixed, waiting for a check" value={data.waiting_for_check} />
            <Stat
              label="Average repair time"
              value={formatHours(data.average_repair_hours)}
              note={
                data.average_repair_hours === null
                  ? `No repairs in the last ${days} days`
                  : `Repairs in the last ${days} days`
              }
            />
          </dl>
          <div className="columns">
            <section>
              <h2>Problems reported, last {days} days</h2>
              {data.by_category.length === 0 ? (
                <p className="muted">Nothing was reported.</p>
              ) : (
                <BarList
                  rows={data.by_category.map(({ category, count }) => ({
                    key: category,
                    name: CATEGORIES[category],
                    count,
                  }))}
                />
              )}
            </section>
            <section>
              <h2>PCs with the most problems, last {days} days</h2>
              {data.worst_pcs.length === 0 ? (
                <p className="muted">Nothing was reported.</p>
              ) : (
                <BarList
                  rows={data.worst_pcs.map(({ qr_token, lab, label, count }) => ({
                    key: qr_token,
                    name: (
                      <Link to={`/pc/${qr_token}`}>
                        {lab}, {label}
                      </Link>
                    ),
                    count,
                  }))}
                />
              )}
            </section>
          </div>
        </>
      )}
    </>
  )
}
