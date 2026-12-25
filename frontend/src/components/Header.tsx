import { Link } from 'react-router-dom'
import { useAuth } from '../auth'
import { initials } from '../lib/format'

export function Header() {
  const { me } = useAuth()
  return (
    <header className="topbar">
      <Link to="/" className="brand">Team Tasks</Link>
      <div className="row">
        <Link to="/assets" className="btn">Assets</Link>
        <Link to="/projects" className="btn">Projects</Link>
        <Link to="/tasks/new" className="btn btn--primary">+ New task</Link>
        {me && (
          <Link to="/profile" className="avatar avatar--lg" aria-label={`Your profile: ${me.name}`}>
            {initials(me.name)}
          </Link>
        )}
      </div>
    </header>
  )
}
