import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { HistoryList } from '../components/HistoryList'
import { PriorityMark, RepeatIcon } from '../components/Marks'
import { OccurrencePanel } from '../components/OccurrencePanel'
import { ErrorBox, Loading } from '../components/States'
import { WhatsAppNudge } from '../components/WhatsAppNudge'
import { scheduleText, shortDate } from '../lib/format'
import { useLoad } from '../lib/useLoad'
import type { HistoryItem, Occurrence, TaskDetail } from '../types'

const PAGE = 30

export function TaskPage() {
  const { id = '' } = useParams()
  const nav = useNavigate()
  const { me } = useAuth()
  const [sp, setSp] = useSearchParams()
  const task = useLoad(() => api.get<TaskDetail>(`/tasks/${id}`), [id])
  const hist = useLoad(() => api.get<HistoryItem[]>(`/tasks/${id}/occurrences?limit=${PAGE}`), [id])
  const [items, setItems] = useState<HistoryItem[]>([])
  const [more, setMore] = useState(false)
  useEffect(() => { if (hist.data) { setItems(hist.data); setMore(hist.data.length >= PAGE) } }, [hist.data])

  const occId = sp.get('o') ?? task.data?.current_occurrence_id ?? null
  const occ = useLoad(() => (occId ? api.get<Occurrence>(`/occurrences/${occId}`) : Promise.resolve(null)), [occId])
  const today = me?.today ?? ''

  const apply = (o: Occurrence) => {
    occ.setData(o)
    setItems((list) => list.map((h) => (h.id === o.id
      ? { ...h, status: o.status, file_count: o.artifacts.length, comment_count: o.comments.length } : h)))
  }
  const refresh = () => { if (occId) api.get<Occurrence>(`/occurrences/${occId}`).then(apply).catch(() => occ.reload()) }
  const older = async () => {
    const last = items[items.length - 1]
    const page = await api.get<HistoryItem[]>(`/tasks/${id}/occurrences?limit=${PAGE}&before=${last.scheduled_date}`)
    setItems([...items, ...page]); setMore(page.length >= PAGE)
  }

  if (task.error) return <main className="page"><ErrorBox message={task.error} onRetry={() => (task.error === 'Not found' ? nav('/') : task.reload())} /></main>
  const t = task.data
  if (!t) return <main className="page"><Loading rows={4} /></main>
  const isCurrent = !sp.get('o') || sp.get('o') === t.current_occurrence_id
  const firstName = t.responsible.name.trim().split(/\s+/)[0] || t.responsible.name
  const nudgeText = `Hey ${firstName} — "${t.name}" is ready for your attention on FUBA.\n\nOpen it here:\n${window.location.origin}/tasks/${t.id}`

  return (
    <main className="page">
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <Link to="/" className="btn btn--link">← All tasks</Link>
        {t.can_edit && <Link to={`/tasks/${t.id}/edit`} className="btn">Edit task</Link>}
      </div>
      <div className="task-head">
        <h1>{t.name}</h1>
        {t.description && <p className="muted" style={{ whiteSpace: 'pre-wrap' }}>{t.description}</p>}
        {t.completion_criteria && (
          <div className="task-criteria">
            <h2>Completion criteria</h2>
            <p>{t.completion_criteria}</p>
          </div>
        )}
        <div className="facts">
          <PriorityMark priority={t.priority} />
          {t.project && <span>Project: {t.project.name}</span>}
          <span>{t.completion_mode === 'review_required' ? 'Creator review required' : 'No creator review required'}</span>
          {(t.baseline !== null || t.target !== null) && (
            <span>
              Measurement: {t.baseline ?? '—'} → {t.target ?? '—'}{t.measurement_unit ? ` ${t.measurement_unit}` : ''}
            </span>
          )}
          <span className="row" style={{ gap: 'var(--space-1)' }}><RepeatIcon />{scheduleText(t)}</span>
          <span>Responsible: {t.responsible.name}</span>
          {t.participants.length > 0 && <span>With: {t.participants.map((p) => p.name).join(', ')}</span>}
          <span>Created by: {t.creator.name}{t.creator.id === me?.id ? ' (you)' : ''}</span>
        </div>
        <WhatsAppNudge label="Copy WhatsApp nudge" text={nudgeText} />
      </div>
      {t.deliverables.length > 0 && (
        <section className="task-deliverables" aria-labelledby="task-deliverables-heading">
          <h2 id="task-deliverables-heading">Expected deliverables</h2>
          <ul>
            {t.deliverables.map((item) => (
              <li key={item.id}>
                <strong>{item.title}</strong>
                <span className="muted"> · {item.content_type.toUpperCase()} · {item.is_required ? 'Required' : 'Optional'}</span>
                {item.description && <p className="muted">{item.description}</p>}
              </li>
            ))}
          </ul>
        </section>
      )}
      <div className="task-body">
        {occ.error && <ErrorBox message={occ.error} onRetry={occ.reload} />}
        {!occ.error && occId && !occ.data && <div className="current"><Loading rows={4} /></div>}
        {occ.data && <OccurrencePanel key={occ.data.id} occ={occ.data} today={today} isCurrent={isCurrent} onChange={apply} onRefresh={refresh} />}
        {!occId && (
          <div className="current"><h2>Starts {shortDate(t.start_date)}</h2><p className="muted">Nothing to do yet. Work appears here on that day.</p></div>
        )}
        <HistoryList items={items} activeId={occId} today={today} hasMore={more}
          onPick={(oid) => setSp(oid === t.current_occurrence_id ? {} : { o: oid })} onMore={older} />
      </div>
    </main>
  )
}
