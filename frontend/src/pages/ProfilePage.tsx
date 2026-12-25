import { FormEvent, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { WhatsAppNudge } from '../components/WhatsAppNudge'
import { initials } from '../lib/format'
import { LIMITS } from '../vocab.generated'

export function ProfilePage() {
  const { me, refresh, clear } = useAuth()
  const nav = useNavigate()
  const [name, setName] = useState(me?.name ?? '')
  const [saved, setSaved] = useState(false)
  const [email, setEmail] = useState('')
  const [link, setLink] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  if (!me) return null

  const save = async (e: FormEvent) => {
    e.preventDefault()
    setError(null)
    try { await api.patch('/me', { name }); await refresh(); setSaved(true) } catch (err) { setError((err as Error).message) }
  }
  const invite = async (e: FormEvent) => {
    e.preventDefault()
    setError(null); setLink(null)
    try {
      const r = await api.post<{ token: string }>('/invites', { email })
      setLink(`${window.location.origin}/invite/${r.token}`); setEmail('')
    } catch (err) { setError((err as Error).message) }
  }
  const signOut = async () => { await api.post('/auth/logout'); clear(); nav('/login') }

  return (
    <main className="page page--narrow">
      <div className="panel">
        <div className="row">
          <span className="avatar avatar--lg" aria-hidden="true">{initials(me.name)}</span>
          <div><h2>Profile</h2><div className="muted">{me.email} · {me.team.name}</div></div>
        </div>
        <form className="stack" onSubmit={save}>
          <label className="field">Name
            <input className="input" required maxLength={LIMITS.userName} value={name} onChange={(e) => { setName(e.target.value); setSaved(false) }} />
          </label>
          <div className="row"><button type="submit" className="btn">Save name</button>{saved && <span role="status" className="muted">Saved</span>}</div>
        </form>
        {me.is_team_creator && (
          <form className="stack divider" onSubmit={invite}>
            <h3>Invite a teammate</h3>
            <p className="muted">Only the team creator sees this. The link works once and expires in 7 days.</p>
            <input className="input" type="email" required aria-label="Teammate email" placeholder="Teammate email" value={email} onChange={(e) => setEmail(e.target.value)} />
            <button type="submit" className="btn btn--primary">Create invite link</button>
            {link && (
              <div className="banner banner--ok stack-sm" role="status">
                <div>Send this link to them:</div>
                <input className="input" readOnly aria-label="Invite link" value={link} onFocus={(e) => e.target.select()} />
                <WhatsAppNudge
                  label="Copy WhatsApp invite"
                  text={`Hi — glad you’re joining us on FUBA.\n\nHere’s your private invite to get set up (takes ~1 min):\n${link}\n\nIf the link stops working, just reply here.`}
                />
              </div>
            )}
          </form>
        )}
        {error && <p className="error-text" role="alert">{error}</p>}
        <button type="button" className="btn" onClick={signOut}>Sign out</button>
      </div>
    </main>
  )
}
