import { FormEvent, useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'

export function LoginPage() {
  const { me, refresh } = useAuth()
  const nav = useNavigate()
  const from = (useLocation().state as { from?: string } | null)?.from ?? '/'
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  if (me) return <Navigate to={from} replace />

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true); setError(null)
    try {
      await api.post('/auth/login', { email, password })
      await refresh()
      nav(from, { replace: true })
    } catch (err) { setError((err as Error).message) }
    setBusy(false)
  }

  return (
    <div className="centered">
      <form className="panel panel--auth" onSubmit={submit}>
        <div className="brand">Team Tasks</div>
        <h1>Sign in</h1>
        <label className="field">Email
          <input className="input" type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label className="field">Password
          <input className="input" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        {error && <p className="error-text" role="alert">{error}</p>}
        <button type="submit" className="btn btn--primary btn--lg" disabled={busy}>Sign in</button>
        <p className="muted">New here? Open the invite link your team creator sent you.</p>
      </form>
    </div>
  )
}
