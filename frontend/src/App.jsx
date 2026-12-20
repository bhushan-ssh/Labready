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
import SignupPage from './pages/SignupPage.jsx'

function Layout() {
  const { user, logout } = useAuth()
  const location = useLocation()
  const [error, setError] = useState('')

  // Remember the page, so scanning a QR code still works after logging in.
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />

  async function handleLogout() {
    try {
      await logout()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">
          LabReady
        </Link>
        <nav className="nav" aria-label="Main">
          <NavLink to="/" end>
            Labs
          </NavLink>
          <NavLink to="/practicals">Practicals</NavLink>
          {user.is_lab_staff && <NavLink to="/issues">Problems</NavLink>}
          {user.is_lab_staff && <NavLink to="/dashboard">Dashboard</NavLink>}
        </nav>
        <div className="account">
          <span>{user.first_name || user.username}</span>
          <button type="button" className="button quiet" onClick={handleLogout}>
            Log out
          </button>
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

export default function App() {
  const { status, refresh } = useAuth()

  if (status === 'loading') return <p className="centered">Loading…</p>
  if (status === 'error') {
    return (
      <div className="centered">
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
      <Route path="/signup" element={<SignupPage />} />
      <Route element={<Layout />}>
        <Route index element={<LabsPage />} />
        <Route path="/labs/:labId" element={<LabMapPage />} />
        <Route path="/labs/:labId/qr" element={<QrCodesPage />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/practicals" element={<PracticalsPage />} />
        <Route path="/issues" element={<IssuesPage />} />
        <Route path="/pc/:qrToken" element={<ComputerPage />} />
        <Route path="*" element={<h1>Page not found</h1>} />
      </Route>
    </Routes>
  )
}
