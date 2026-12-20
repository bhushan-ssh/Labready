import { useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router'
import { useAuth } from '../auth.jsx'
import LoadState from '../LoadState.jsx'
import { useApi } from '../useApi.js'

export default function SignupPage() {
  const { user, signup } = useAuth()
  const location = useLocation()
  const { data: rules, error: loadError, reload } = useApi('/auth/signup/')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to={location.state?.from ?? '/'} replace />

  async function handleSubmit(event) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setBusy(true)
    setError('')
    try {
      await signup(Object.fromEntries(form))
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <main className="login">
      <h1>Create a student account</h1>
      {!rules && <LoadState error={loadError} onRetry={reload} />}
      {rules && !rules.open && (
        <p className="notice partial">Sign-up is closed. Ask the lab staff for an account.</p>
      )}
      {rules?.open && (
        <form className="card stack" onSubmit={handleSubmit}>
          <label>
            Username
            <input
              name="username"
              autoComplete="username"
              autoCapitalize="none"
              maxLength="150"
              required
            />
          </label>
          <label>
            College email
            <input
              name="email"
              type="email"
              autoComplete="email"
              placeholder={`name@${rules.email_domains[0]}`}
              required
            />
          </label>
          <label>
            Password
            <input
              name="password"
              type="password"
              autoComplete="new-password"
              minLength="8"
              maxLength="128"
              required
            />
            <small className="muted">At least 8 characters, and not a common password.</small>
          </label>
          {error && (
            <p className="notice bad" role="alert">
              {error}
            </p>
          )}
          <button className="button primary" disabled={busy}>
            {busy ? 'Creating account…' : 'Create account'}
          </button>
        </form>
      )}
      <p>
        Already have an account?{' '}
        <Link to="/login" state={location.state}>
          Log in
        </Link>
      </p>
    </main>
  )
}
