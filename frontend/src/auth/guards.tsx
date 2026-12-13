import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuth } from './AuthContext'

function CheckingSession() {
  return <p className="page-status">Checking your session...</p>
}

/** Wraps routes that need a logged-in user; others are sent to /login. */
export function RequireAuth() {
  const { status, user } = useAuth()
  const location = useLocation()

  if (status === 'loading') return <CheckingSession />
  if (user === null) {
    // Remember where the visitor was going, to return there after login.
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }
  return <Outlet />
}

/** Wraps /login and /register; a logged-in user is sent to their shelf. */
export function GuestOnly() {
  const { status, user } = useAuth()
  const location = useLocation()

  if (status === 'loading') return <CheckingSession />
  if (user !== null) {
    const from = (location.state as { from?: string } | null)?.from
    return <Navigate to={from ?? '/shelf'} replace />
  }
  return <Outlet />
}
