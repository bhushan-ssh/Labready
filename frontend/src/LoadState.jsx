/** Shown while a page loads, or when it could not load. */
export default function LoadState({ error, onRetry }) {
  if (!error) return <p className="muted">Loading…</p>
  if (error.status === 404) return <h1>Not found</h1>
  return (
    <div className="notice bad" role="alert">
      <p>{error.message}</p>
      <button type="button" className="button" onClick={onRetry}>
        Try again
      </button>
    </div>
  )
}
