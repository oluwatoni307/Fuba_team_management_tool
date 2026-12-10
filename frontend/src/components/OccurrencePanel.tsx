import { useState } from 'react'
import { api } from '../api'
import { useAuth } from '../auth'
import { dayTitle, stampOf } from '../lib/format'
import type { Comment, Occurrence } from '../types'
import { Discussion } from './Discussion'
import { FilesPanel } from './FilesPanel'
import { StatusPill } from './Marks'
import { RejectDialog } from './RejectDialog'

interface Props {
  occ: Occurrence; today: string; isCurrent: boolean
  onChange: (o: Occurrence) => void; onRefresh: () => void
}

function subtitle(o: Occurrence, today: string, tz: string): string {
  if (o.status === 'awaiting' && o.completed_by && o.completed_at) return `${o.completed_by.name} marked this done · ${stampOf(o.completed_at, today, tz)}`
  if (o.status === 'approved' && o.approved_by && o.approved_at) return `Approved by ${o.approved_by.name} · ${stampOf(o.approved_at, today, tz)}`
  return 'Not done yet'
}

export function OccurrencePanel({ occ, today, isCurrent, onChange, onRefresh }: Props) {
  const { me } = useAuth()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [rejecting, setRejecting] = useState(false)

  const act = async (action: 'complete' | 'approve' | 'reject', body?: unknown) => {
    setBusy(true); setError(null)
    try {
      onChange(await api.post<Occurrence>(`/occurrences/${occ.id}/${action}`, body))
      setRejecting(false)
    } catch (e) { setError((e as Error).message) }
    setBusy(false)
  }

  const lastReject = [...occ.events].reverse().find((e) => e.type === 'rejected')
  const addComment = (c: Comment) => onChange({ ...occ, comments: [...occ.comments, c] })

  return (
    <section className={`current${isCurrent ? '' : ' current--past'}`} aria-label="Work for this day">
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <div className="stack-sm" style={{ gap: 'var(--space-1)' }}>
          <h2>{dayTitle(occ.scheduled_date, today)}</h2>
          <div className="muted">{subtitle(occ, today, me?.team.timezone ?? 'UTC')}</div>
        </div>
        <StatusPill status={occ.status} />
      </div>

      {occ.status === 'rejected' && lastReject && (
        <div className="banner banner--no" role="status">
          <b>↺ {lastReject.actor?.name ?? 'The creator'} asked for changes</b><br />{lastReject.note}
        </div>
      )}
      {occ.status === 'awaiting' && !occ.can_review && (
        <div className="banner banner--wait" role="status">Waiting for {occ.creator.name} to review.</div>
      )}

      <div className="row">
        {occ.can_complete && (
          <button type="button" className="btn btn--primary btn--lg" disabled={busy} onClick={() => act('complete')}>
            ✓ {occ.status === 'rejected' ? 'Mark as done again' : 'Mark as done'}
          </button>
        )}
        {occ.can_review && (
          <>
            <button type="button" className="btn btn--approve btn--lg" disabled={busy} onClick={() => act('approve')}>✓ Approve</button>
            <button type="button" className="btn btn--danger btn--lg" disabled={busy} onClick={() => setRejecting(true)}>↺ Reject with feedback</button>
          </>
        )}
      </div>
      {error && !rejecting && <p className="error-text" role="alert">{error}</p>}

      <FilesPanel occ={occ} onChanged={onRefresh} />
      <Discussion occ={occ} today={today} onAdded={addComment} />
      <RejectDialog open={rejecting} busy={busy} error={rejecting ? error : null}
        onCancel={() => { setRejecting(false); setError(null) }} onSubmit={(note) => act('reject', { note })} />
    </section>
  )
}
