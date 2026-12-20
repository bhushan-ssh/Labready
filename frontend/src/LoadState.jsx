/** Shown while a page loads, or when it could not load. */
export default function LoadState({ error, onRetry }) {
  if (!error) return <p className="empty">Loading…</p>
  if (error.status === 404) {
    return (
      <div className="empty">
        <h1>Not found</h1>
        <p>This link doesn't match anything in LabReady.</p>
      </div>
    )
  }
  return (
    <div className="empty" role="alert">
      <p>{error.message}</p>
      <button type="button" className="button" onClick={onRetry}>
        Try again
      </button>
    </div>
  )
}
