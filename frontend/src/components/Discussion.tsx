import { FormEvent, useState } from 'react'
import { api } from '../api'
import { useAuth } from '../auth'
import { stampOf } from '../lib/format'
import type { Comment, Occurrence } from '../types'
import { LIMITS } from '../vocab.generated'

interface Props { occ: Occurrence; today: string; onAdded: (c: Comment) => void }

export function Discussion({ occ, today, onAdded }: Props) {
  const { me } = useAuth()
  const tz = me?.team.timezone ?? 'UTC'
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const send = async (e: FormEvent) => {
    e.preventDefault()
    if (!text.trim()) return
    setBusy(true); setError(null)
    try {
      onAdded(await api.post<Comment>(`/occurrences/${occ.id}/comments`, { content: text }))
      setText('')
    } catch (err) { setError((err as Error).message) }
    setBusy(false)
  }

  return (
    <section className="stack divider" aria-label="Discussion">
      <h3>Discussion</h3>
      {occ.comments.length === 0 && <p className="muted">No comments yet.</p>}
      {occ.comments.map((c) => (
        <div key={c.id} className="comment">
          <div><b>{c.author?.name ?? 'Someone'}</b> <span className="muted small">{stampOf(c.created_at, today, tz)}</span></div>
          <div style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{c.content}</div>
        </div>
      ))}
      <form className="comment-form" onSubmit={send}>
        <input className="input" aria-label="Write a comment" placeholder="Write a comment" value={text} onChange={(e) => setText(e.target.value)} maxLength={LIMITS.comment} />
        <button type="submit" className="btn btn--primary" disabled={busy || !text.trim()}>Send</button>
      </form>
      {error && <p className="error-text" role="alert">{error}</p>}
    </section>
  )
}
