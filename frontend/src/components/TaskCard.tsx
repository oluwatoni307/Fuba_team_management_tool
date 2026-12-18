import { Link } from 'react-router-dom'
import { initials, plural, scheduleText, shortDate } from '../lib/format'
import type { Card } from '../types'
import { PriorityMark, RepeatIcon, StatusPill } from './Marks'

function alertText(c: Card): string {
  if (c.status === 'upcoming' && c.start_date) return `Starts ${shortDate(c.start_date)}`
  const parts = []
  if (c.older_open) parts.push(`${c.older_open} older open`)
  const waitingElsewhere = c.awaiting_count - (c.status === 'awaiting' ? 1 : 0)
  if (waitingElsewhere > 0) parts.push(`${waitingElsewhere} awaiting approval`)
  return parts.join(' · ')
}

export function TaskCard({ card }: { card: Card }) {
  return (
    <Link to={`/tasks/${card.id}`} className="card">
      <div className="card__top">
        <StatusPill status={card.status} />
        <PriorityMark priority={card.priority} />
      </div>
      <div className="stack-sm" style={{ gap: 'var(--space-1)' }}>
        <div className="card__name ellipsis">{card.name}</div>
        <div className="muted ellipsis">{card.description || 'No description'}</div>
        {card.project && <div className="small">{card.project.name}</div>}
      </div>
      <div className="card__meta">
        <RepeatIcon />
        <span className="ellipsis">{scheduleText(card)}</span>
      </div>
      <div className="card__alert">{alertText(card)}</div>
      <div className="card__foot">
        <div className="row" style={{ gap: 'var(--space-2)', flexWrap: 'nowrap', minWidth: 0 }}>
          <span className="avatar" aria-hidden="true">{initials(card.responsible.name)}</span>
          <span className="ellipsis" style={{ fontWeight: 'var(--weight-medium)' }}>{card.responsible.name}</span>
        </div>
        <div className="muted small">
          {plural(card.people_count, 'person', 'people')} · {plural(card.file_count, 'file')} · {plural(card.comment_count, 'comment')}
        </div>
      </div>
    </Link>
  )
}
