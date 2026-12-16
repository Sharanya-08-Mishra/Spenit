import { Link } from 'react-router-dom'
import Logo from '../components/Logo'

export default function AuthLayout({ title, subtitle, children, footer }) {
  return (
    <div className="auth-shell">
      <aside className="auth-aside" aria-hidden="false">
        <Link to="/" className="auth-brand" aria-label="Spenit home">
          <Logo size={38} light />
        </Link>
        <div className="auth-aside-body">
          <h2>Know where every rupee goes on campus.</h2>
          <p>Budgets, group expenses and smart insights built for Woxsen University students.</p>
          <ul className="auth-points">
            <li>Monthly budgets for cafeteria and campus spending</li>
            <li>Split bills and trip costs with friends, fairly</li>
            <li>Spot unusual spending before it becomes a problem</li>
          </ul>
        </div>
        <div className="auth-orbs" aria-hidden="true">
          <span />
          <span />
        </div>
      </aside>
      <main className="auth-main">
        <div className="auth-card">
          <div className="auth-mobile-brand">
            <Logo size={34} />
          </div>
          <h1>{title}</h1>
          <p className="auth-subtitle">{subtitle}</p>
          {children}
          <p className="auth-footer">{footer}</p>
        </div>
      </main>
    </div>
  )
}
