import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import Spinner from './Spinner'

function FullPageLoader() {
  return (
    <div className="page-loader" role="status" aria-live="polite">
      <Spinner size={28} />
      <span>Restoring your session…</span>
    </div>
  )
}

/** Renders child routes only for authenticated users; otherwise redirects to /login. */
export function ProtectedRoute() {
  const { status } = useAuth()
  const location = useLocation()
  if (status === 'loading') return <FullPageLoader />
  if (status !== 'authenticated') return <Navigate to="/login" replace state={{ from: location }} />
  return <Outlet />
}

/** Login/register pages: authenticated users are sent to the dashboard. */
export function PublicOnlyRoute() {
  const { status } = useAuth()
  if (status === 'loading') return <FullPageLoader />
  if (status === 'authenticated') return <Navigate to="/dashboard" replace />
  return <Outlet />
}
