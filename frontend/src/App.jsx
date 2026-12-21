import { useState } from 'react'
import { Link, Navigate, NavLink, Outlet, Route, Routes, useLocation } from 'react-router'
import { useAuth } from './auth.jsx'
import ComputerPage from './pages/ComputerPage.jsx'
import DashboardPage from './pages/DashboardPage.jsx'
import IssuesPage from './pages/IssuesPage.jsx'
import LabMapPage from './pages/LabMapPage.jsx'
import LabsPage from './pages/LabsPage.jsx'
import LoginPage from './pages/LoginPage.jsx'
import PracticalsPage from './pages/PracticalsPage.jsx'
import QrCodesPage from './pages/QrCodesPage.jsx'

function Layout() {
  const { user, logout } = useAuth()
  const [error, setError] = useState('')

  async function handleLogout() {
    setError('')
    try {
      await logout()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <header className="topbar">
        <div className="topbar-inner">
          <Link to="/" className="brand">
            LabReady
          </Link>
          {user?.is_lab_staff && (
            <nav className="nav" aria-label="Main">
              <NavLink to="/" end>
                Labs
              </NavLink>
              <NavLink to="/issues">Problems</NavLink>
              <NavLink to="/practicals">Practicals</NavLink>
              <NavLink to="/dashboard">Dashboard</NavLink>
            </nav>
          )}
          <div className="account">
            {user ? (
              <>
                <span>{user.first_name || user.username}</span>
                <button type="button" className="pill" onClick={handleLogout}>
                  Log out
                </button>
              </>
            ) : (
              <Link to="/login" className="pill">
                Staff login
              </Link>
            )}
          </div>
        </div>
      </header>
      <main>
        {error && (
          <p className="notice bad" role="alert">
            {error}
          </p>
        )}
        <Outlet />
      </main>
    </>
  )
}

/** Pages only lab staff can open. The API checks this again for every request. */
function StaffOnly() {
  const { user } = useAuth()
  const { pathname, search } = useLocation()
  if (!user) return <Navigate to="/login" replace state={{ from: pathname + search }} />
  return user.is_lab_staff ? <Outlet /> : <Navigate to="/" replace />
}

function NotFound() {
  return (
    <div className="empty">
      <h1>Page not found</h1>
      <Link to="/">See all labs</Link>
    </div>
  )
}

export default function App() {
  const { status, refresh } = useAuth()

  if (status === 'loading') return <p className="empty">Loading…</p>
  if (status === 'error') {
    return (
      <div className="empty">
        <p>LabReady isn't responding.</p>
        <button type="button" className="button" onClick={refresh}>
          Try again
        </button>
      </div>
    )
  }
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<Layout />}>
        <Route index element={<LabsPage />} />
        <Route path="/labs/:labId" element={<LabMapPage />} />
        <Route path="/pc/:qrToken" element={<ComputerPage />} />
        <Route element={<StaffOnly />}>
          <Route path="/labs/:labId/qr" element={<QrCodesPage />} />
          <Route path="/issues" element={<IssuesPage />} />
          <Route path="/practicals" element={<PracticalsPage />} />
          <Route path="/dashboard" element={<DashboardPage />} />
        </Route>
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}
