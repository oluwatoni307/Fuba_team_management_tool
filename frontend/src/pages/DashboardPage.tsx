import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { EmptyBox, ErrorBox, Loading } from '../components/States'
import { TaskCard } from '../components/TaskCard'
import { longDate } from '../lib/format'
import { useLoad } from '../lib/useLoad'
import type { Card, User } from '../types'

const STATUSES = [['', 'All statuses'], ['pending', 'Pending'], ['awaiting', 'Awaiting approval'],
  ['approved', 'Approved'], ['rejected', 'Rejected'], ['upcoming', 'Upcoming']]

export function DashboardPage() {
  const { me } = useAuth()
  const [q, setQ] = useState('')
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [who, setWho] = useState('')
  useEffect(() => { const t = setTimeout(() => setSearch(q), 250); return () => clearTimeout(t) }, [q])

  const members = useLoad(() => api.get<User[]>('/members'), [])
  const cards = useLoad(() => {
    const p = new URLSearchParams()
    if (search) p.set('q', search)
    if (status) p.set('status', status)
    if (who) p.set('responsible_id', who)
    return api.get<Card[]>(`/tasks?${p}`)
  }, [search, status, who])

  const filtered = Boolean(search || status || who)
  const waiting = (cards.data ?? []).filter((c) => c.status === 'awaiting' && c.creator_id === me?.id).length
  const sub = [me ? longDate(me.today) : '', !filtered && waiting ? `${waiting} waiting for your approval` : ''].filter(Boolean).join(' · ')

  return (
    <main className="page">
      <div className="stack-sm">
        <h1>Tasks</h1>
        <div className="muted">{sub}</div>
      </div>
      <div className="filters">
        <input className="input search" type="search" aria-label="Search tasks by name" placeholder="Search by task name" value={q} onChange={(e) => setQ(e.target.value)} />
        <select className="input" aria-label="Filter by status" value={status} onChange={(e) => setStatus(e.target.value)}>
          {STATUSES.map(([v, label]) => <option key={v} value={v}>{label}</option>)}
        </select>
        <select className="input" aria-label="Filter by responsible person" value={who} onChange={(e) => setWho(e.target.value)}>
          <option value="">Anyone responsible</option>
          {(members.data ?? []).map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
        </select>
      </div>
      {cards.error && <ErrorBox message="Tasks didn’t load. Check your connection and try again." onRetry={cards.reload} />}
      {!cards.error && !cards.data && <Loading />}
      {cards.data && cards.data.length === 0 && (
        filtered
          ? <EmptyBox>No tasks match. Try a different search or filter.</EmptyBox>
          : <div className="state-box"><p className="muted">No tasks yet. Create the first one for your team.</p><Link to="/tasks/new" className="btn btn--primary">+ New task</Link></div>
      )}
      {cards.data && cards.data.length > 0 && (
        <div className="card-grid">{cards.data.map((c) => <TaskCard key={c.id} card={c} />)}</div>
      )}
    </main>
  )
}
