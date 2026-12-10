import { plural, shortDate } from '../lib/format'
import { STATUS_LABEL } from '../lib/labels'
import type { HistoryItem } from '../types'

interface Props { items: HistoryItem[]; activeId: string | null; today: string; hasMore: boolean; onPick: (id: string) => void; onMore: () => void }

export function HistoryList({ items, activeId, today, hasMore, onPick, onMore }: Props) {
  return (
    <aside className="side" aria-label="History">
      <h2 style={{ fontSize: 'var(--text-xl)' }}>History</h2>
      {items.length === 0 && <p className="muted">Nothing yet.</p>}
      {items.map((h) => (
        <button
          key={h.id} type="button" aria-current={h.id === activeId}
          className={`hist${h.status !== 'approved' && h.scheduled_date < today ? ' hist--open' : ''}`}
          onClick={() => onPick(h.id)}
        >
          <b>{shortDate(h.scheduled_date)}</b>
          <span>{STATUS_LABEL[h.status].symbol} {STATUS_LABEL[h.status].word} · {plural(h.file_count, 'file')}</span>
        </button>
      ))}
      {hasMore && <button type="button" className="btn btn--link" onClick={onMore}>Show older</button>}
    </aside>
  )
}
