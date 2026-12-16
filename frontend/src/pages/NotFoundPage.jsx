import { Link } from 'react-router-dom'
import Logo from '../components/Logo'

export default function NotFoundPage() {
  return (
    <div className="page-loader notfound">
      <Logo size={40} />
      <h1>404</h1>
      <p>We couldn&apos;t find that page.</p>
      <Link to="/dashboard" className="btn btn-primary">Back to Spenit</Link>
    </div>
  )
}
