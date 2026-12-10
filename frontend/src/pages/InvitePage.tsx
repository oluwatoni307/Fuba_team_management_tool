import { FormEvent, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { ErrorBox, Loading } from '../components/States'
import { useLoad } from '../lib/useLoad'
import { LIMITS } from '../vocab.generated'

export function InvitePage() {
  const { token = '' } = useParams()
  const { refresh } = useAuth()
  const nav = useNavigate()
  const info = useLoad(() => api.get<{ email: string; team: string }>(`/invites/${token}`), [token])
  const [name, setName] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true); setError(null)
    try {
      await api.post('/invites/accept', { token, name, password })
      await refresh()
      nav('/', { replace: true })
    } catch (err) { setError((err as Error).message) }
    setBusy(false)
  }

  return (
    <div className="centered">
      <form className="panel panel--auth" onSubmit={submit}>
        <div className="brand">Team Tasks</div>
        {info.loading && <Loading />}
        {info.error && <ErrorBox message="This invite link is not valid. Ask your team creator for a new one." />}
        {info.data && (
          <>
            <h1>Join {info.data.team}</h1>
            <p className="muted">Your email: <b>{info.data.email}</b></p>
            <label className="field">Your name
              <input className="input" required maxLength={LIMITS.userName} autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} />
            </label>
            <label className="field">Choose a password
              <input className="input" type="password" required minLength={LIMITS.passwordMin} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />
              <span className="hint">At least 10 characters.</span>
            </label>
            {error && <p className="error-text" role="alert">{error}</p>}
            <button type="submit" className="btn btn--primary btn--lg" disabled={busy}>Create account</button>
          </>
        )}
        <Link to="/login">I already have an account</Link>
      </form>
    </div>
  )
}
