import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth'
import { initials } from '../lib/format'

function readIsDark(): boolean {
  const saved = document.documentElement.dataset.theme
  if (saved === 'dark') return true
  if (saved === 'light') return false
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ?? false
}

export function Header() {
  const { me } = useAuth()
  const [dark, setDark] = useState<boolean>(readIsDark)

  const toggleTheme = () => {
    const next = !dark
    const mode = next ? 'dark' : 'light'
    document.documentElement.dataset.theme = mode
    try { localStorage.setItem('tt:theme', mode) } catch { /* ignore */ }
    setDark(next)
  }

  return (
    <header className="topbar">
      <Link to="/" className="brand">fuba</Link>
      <div className="row">
        <Link to="/assets" className="btn">Assets</Link>
        <Link to="/projects" className="btn">Projects</Link>
        <button type="button" className="btn" onClick={toggleTheme} aria-label={dark ? 'Switch to light mode' : 'Switch to dark mode'}>
          {dark ? 'Light' : 'Dark'}
        </button>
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
