import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { PriorityMark, StatusPill } from '../components/Marks'
import { Select } from '../components/Select'
import { EmptyBox, ErrorBox, Loading } from '../components/States'
import { TaskCard } from '../components/TaskCard'
import { initials, longDate, plural, shortDate } from '../lib/format'
import { useLoad } from '../lib/useLoad'
import type { Card, Project, User } from '../types'

type ViewMode = 'cards' | 'table'
const VIEW_KEY = 'tt:view'

function loadView(): ViewMode {
  try {
    const saved = localStorage.getItem(VIEW_KEY)
    if (saved === 'cards' || saved === 'table') return saved
  } catch { /* Storage can be unavailable in privacy modes. */ }
  return window.innerWidth <= 700 ? 'cards' : 'table'
}

const STATUSES = [['', 'All statuses'], ['pending', 'Pending'], ['awaiting', 'Awaiting approval'],
  ['approved', 'Approved'], ['rejected', 'Rejected'], ['completed', 'Completed'], ['upcoming', 'Upcoming']]

function TaskTable({ cards }: { cards: Card[] }) {
  return (
    <div className="table-wrap">
      <table className="task-table">
        <thead>
          <tr><th>Task</th><th>Responsible</th><th>Start</th><th>Due</th><th>Status</th></tr>
        </thead>
        <tbody>
          {cards.map((c) => {
            const due = c.end_date ?? c.current_date
            const meta = [
              c.older_open ? `${c.older_open} older open` : '',
              c.file_count ? plural(c.file_count, 'file') : '',
              c.comment_count ? plural(c.comment_count, 'comment') : '',
            ].filter(Boolean).join(' · ')
            return (
              <tr key={c.id}>
                <td>
                  <Link to={`/tasks/${c.id}`} className="task-table__title">{c.name}</Link>
                  {c.project && <div className="muted small">{c.project.name}</div>}
                  {(c.priority === 'high' || meta) && (
                    <div className="task-table__sub">
                      {c.priority === 'high' && <PriorityMark priority={c.priority} />}
                      {meta && <span className="muted small">{meta}</span>}
                    </div>
                  )}
                </td>
                <td>
                  <div className="row" style={{ gap: 'var(--space-2)', flexWrap: 'nowrap' }}>
                    <span className="avatar" aria-hidden="true">{initials(c.responsible.name)}</span>
                    <span>{c.responsible.name}</span>
                  </div>
                </td>
                <td className="muted">{shortDate(c.start_date)}</td>
                <td className="muted">{due ? shortDate(due) : '—'}</td>
                <td><StatusPill status={c.status} /></td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

export function DashboardPage() {
  const { me } = useAuth()
  const [params] = useSearchParams()
  const [view, setView] = useState<ViewMode>(loadView)
  const [q, setQ] = useState('')
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [who, setWho] = useState('')
  const [projectId, setProjectId] = useState(params.get('project_id') ?? '')
  useEffect(() => { const t = setTimeout(() => setSearch(q), 250); return () => clearTimeout(t) }, [q])
  const pickView = (m: ViewMode) => { setView(m); try { localStorage.setItem(VIEW_KEY, m) } catch { /* ignore */ } }

  const members = useLoad(() => api.get<User[]>('/members'), [])
  const projects = useLoad(() => api.get<Project[]>('/projects'), [])
  const cards = useLoad(() => {
    const p = new URLSearchParams()
    if (search) p.set('q', search)
    if (status) p.set('status', status)
    if (who) p.set('responsible_id', who)
    if (projectId) p.set('project_id', projectId)
    return api.get<Card[]>(`/tasks?${p}`)
  }, [search, status, who, projectId])

  const filtered = Boolean(search || status || who || projectId)
  const waiting = (cards.data ?? []).filter((c) => c.status === 'awaiting' && c.creator_id === me?.id).length
  const sub = [me ? longDate(me.today) : '', !filtered && waiting ? `${waiting} waiting for your approval` : ''].filter(Boolean).join(' · ')

  return (
    <main className="page">
      <div className="dash-head">
        <div className="stack-sm">
          <h1>Tasks</h1>
          <div className="muted">{sub}</div>
        </div>
        <div className="seg-view" role="group" aria-label="View mode">
          <button type="button" className="seg-view__btn" aria-pressed={view === 'cards'} onClick={() => pickView('cards')}>Cards</button>
          <button type="button" className="seg-view__btn" aria-pressed={view === 'table'} onClick={() => pickView('table')}>Table</button>
        </div>
      </div>
      <div className="filters">
        <input className="input search" type="search" aria-label="Search tasks by name" placeholder="Search by task name" value={q} onChange={(e) => setQ(e.target.value)} />
        <Select
          ariaLabel="Filter by status"
          value={status}
          options={STATUSES.map(([v, label]) => ({ value: v, label }))}
          onChange={setStatus}
        />
        <Select
          ariaLabel="Filter by responsible person"
          value={who}
          options={[{ value: '', label: 'Anyone responsible' }, ...(members.data ?? []).map((m) => ({ value: m.id, label: m.name }))]}
          onChange={setWho}
        />
        <Select ariaLabel="Filter by project" value={projectId}
          options={[{ value: '', label: 'All projects' }, ...(projects.data ?? []).map((p) => ({ value: p.id, label: p.name }))]}
          onChange={setProjectId} />
      </div>
      {cards.error && <ErrorBox message="Tasks didn’t load. Check your connection and try again." onRetry={cards.reload} />}
      {!cards.error && !cards.data && <Loading />}
      {cards.data && cards.data.length === 0 && (
        filtered
          ? <EmptyBox>No tasks match. Try a different search or filter.</EmptyBox>
          : <div className="state-box"><p className="muted">No tasks yet. Create the first one for your team.</p><Link to="/tasks/new" className="btn btn--primary">+ New task</Link></div>
      )}
      {cards.data && cards.data.length > 0 && (
        view === 'table'
          ? <TaskTable cards={cards.data} />
          : <div className="card-grid">{cards.data.map((c) => <TaskCard key={c.id} card={c} />)}</div>
      )}
    </main>
  )
}
