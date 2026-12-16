import { useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard,
  Receipt,
  Wallet,
  Users,
  Plane,
  Sparkles,
  LogOut,
  Menu,
  X,
  Database,
} from 'lucide-react'
import Logo from '../components/Logo'
import { useAuth } from '../context/AuthContext'
import { seedDemoData } from '../services/finance'

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/expenses', label: 'Expenses', icon: Receipt },
  { to: '/budgets', label: 'Budgets & Campus', icon: Wallet },
  { to: '/groups', label: 'Groups & Splits', icon: Users },
  { to: '/trips', label: 'Trip Planner', icon: Plane },
  { to: '/insights', label: 'Smart Insights', icon: Sparkles },
]

function initials(name = '') {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join('')
}

export default function AppLayout() {
  const { user, token, logout } = useAuth()
  const navigate = useNavigate()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [seeding, setSeeding] = useState(false)
  const [refreshKey, setRefreshKey] = useState(0)
  const [toast, setToast] = useState('')

  const onLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

  const onSeedDemo = async () => {
    setSeeding(true)
    setToast('')
    try {
      await seedDemoData(token)
      setRefreshKey((k) => k + 1)
      setToast('Synthetic Woxsen student demo data loaded!')
      setTimeout(() => setToast(''), 4000)
    } catch (err) {
      setToast(err.message || 'Could not load demo data')
    } finally {
      setSeeding(false)
    }
  }

  return (
    <div className="fintech-shell">
      {sidebarOpen && <div className="sidebar-backdrop" onClick={() => setSidebarOpen(false)} />}
      <aside className={`sidebar${sidebarOpen ? ' open' : ''}`}>
        <div className="sidebar-head">
          <Logo size={32} />
          <button
            type="button"
            className="icon-btn mobile-only"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation"
          >
            <X size={20} />
          </button>
        </div>
        <div className="campus-pill">
          <span className="dot" />
          Woxsen University Edition
        </div>
        <nav className="sidebar-nav" aria-label="Main navigation">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
            >
              <Icon size={18} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-foot">
          <button
            type="button"
            className="demo-btn"
            onClick={onSeedDemo}
            disabled={seeding}
          >
            <Database size={16} />
            <span>{seeding ? 'Loading demo…' : 'Load Demo Data'}</span>
          </button>
          <div className="sidebar-user">
            <span className="avatar">{initials(user?.full_name)}</span>
            <div className="sidebar-user-meta">
              <div className="sidebar-user-name">{user?.full_name}</div>
              <div className="sidebar-user-email">{user?.email}</div>
            </div>
            <button
              type="button"
              className="icon-btn"
              onClick={onLogout}
              title="Log out"
              aria-label="Log out"
            >
              <LogOut size={17} />
            </button>
          </div>
        </div>
      </aside>

      <div className="main-area">
        <header className="mobile-topbar">
          <button
            type="button"
            className="icon-btn"
            onClick={() => setSidebarOpen(true)}
            aria-label="Open navigation"
          >
            <Menu size={22} />
          </button>
          <Logo size={28} />
          <button type="button" className="icon-btn" onClick={onLogout} aria-label="Log out">
            <LogOut size={18} />
          </button>
        </header>

        {toast && <div className="toast-banner">{toast}</div>}

        <main className="main-content">
          <Outlet context={{ refreshKey, triggerRefresh: () => setRefreshKey((k) => k + 1), onSeedDemo, seeding }} />
        </main>
      </div>
    </div>
  )
}
