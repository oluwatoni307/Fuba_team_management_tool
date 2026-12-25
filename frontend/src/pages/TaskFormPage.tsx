import { FormEvent, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { DatePicker } from '../components/DatePicker'
import { ErrorBox, Loading } from '../components/States'
import { Select } from '../components/Select'
import { TaskAdditionalFields } from '../components/TaskAdditionalFields'
import { Weekdays } from '../components/Weekdays'
import { daysText, shortDate } from '../lib/format'
import { useLoad } from '../lib/useLoad'
import { PRIORITY_OPTIONS, RECURRENCE_OPTIONS } from '../lib/labels'
import type { Project, TaskDetail, User } from '../types'
import { fromTask, type TaskFormValues } from '../lib/taskForm'
import { LIMITS } from '../vocab.generated'

export function TaskFormPage() {
  const { id } = useParams()
  const editing = Boolean(id)
  const nav = useNavigate()
  const { me } = useAuth()
  const members = useLoad(() => api.get<User[]>('/members'), [])
  const projects = useLoad(() => api.get<Project[]>('/projects'), [])
  const task = useLoad(() => (id ? api.get<TaskDetail>(`/tasks/${id}`) : Promise.resolve(null)), [id])
  const [f, setF] = useState<TaskFormValues | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [savingDeliverables, setSavingDeliverables] = useState(false)

  useEffect(() => {
    if (!me || f) return
    if (!editing) setF({ name: '', description: '', priority: 'medium', responsible_id: me.id, participant_ids: [],
      recurrence_type: 'one_time', start_date: me.today, end_date: '', weekdays: [0, 1, 2, 3, 4],
      project_id: '', completion_criteria: '', completion_mode: 'review_required',
      baseline: '', target: '', measurement_unit: '', deliverables: [] })
    else if (task.data) setF(fromTask(task.data))
  }, [me, editing, task.data, f])

  if (members.error || task.error || projects.error) return <main className="page"><ErrorBox message={members.error ?? task.error ?? projects.error ?? ''} /></main>
  if (!f || !members.data || !projects.data || !me) return <main className="page page--narrow"><Loading rows={5} /></main>
  if (task.data && !task.data.can_edit) {
    return <main className="page page--narrow"><div className="banner banner--info">Only the task creator can edit this task. <Link to={`/tasks/${task.data.id}`}>Back to the task</Link></div></main>
  }

  const set = <K extends keyof TaskFormValues>(k: K, v: TaskFormValues[K]) => setF({ ...f, [k]: v })
  const recurring = f.recurrence_type !== 'one_time'
  const toggleUser = (uid: string) => set('participant_ids', f.participant_ids.includes(uid) ? f.participant_ids.filter((x) => x !== uid) : [...f.participant_ids, uid])
  const saveDeliverables = async () => {
    if (!editing || !id) return
    setSavingDeliverables(true); setError(null)
    try {
      const saved = await api.put<TaskDetail>(`/tasks/${id}/deliverables`, f.deliverables)
      set('deliverables', saved.deliverables)
    } catch (err) { setError((err as Error).message) }
    setSavingDeliverables(false)
  }

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (f.recurrence_type === 'period' && !f.end_date) { setError('Please pick an end date'); return }
    setBusy(true); setError(null)
    const { deliverables, ...taskFields } = f
    const body = { ...taskFields, ...(!editing ? { deliverables } : {}),
      participant_ids: f.participant_ids.filter((p) => p !== f.responsible_id),
      project_id: f.project_id || null,
      completion_criteria: f.completion_criteria || null,
      baseline: f.baseline === '' ? null : f.baseline,
      target: f.target === '' ? null : f.target,
      measurement_unit: f.measurement_unit || null,
      end_date: f.recurrence_type === 'period' ? f.end_date || null : null, weekdays: recurring ? f.weekdays : [] }
    try {
      const saved = editing ? await api.put<TaskDetail>(`/tasks/${id}`, body) : await api.post<TaskDetail>('/tasks', body)
      nav(`/tasks/${saved.id}`)
    } catch (err) { setError((err as Error).message) }
    setBusy(false)
  }

  const summary = f.recurrence_type === 'one_time'
    ? `↻ Once, on ${shortDate(f.start_date)}.`
    : `↻ ${daysText(f.weekdays)} from ${shortDate(f.start_date)}${f.recurrence_type === 'period' && f.end_date ? ` until ${shortDate(f.end_date)}` : ''}. Dates follow ${me.team.timezone} time.`

  return (
    <main className="page">
      <form className="panel form" onSubmit={submit}>
        <h1>{editing ? 'Edit task' : 'New task'}</h1>
        <label className="field">Name
          <input className="input" required maxLength={LIMITS.taskName} value={f.name} onChange={(e) => set('name', e.target.value)} />
        </label>
        <label className="field">Description
          <textarea className="input" rows={3} maxLength={LIMITS.description} value={f.description} onChange={(e) => set('description', e.target.value)} />
        </label>
        <TaskAdditionalFields value={f} projects={projects.data} onChange={set}
          onSaveDeliverables={editing ? saveDeliverables : undefined}
          savingDeliverables={savingDeliverables} />
        <fieldset className="field"><legend>Priority</legend>
          <div className="seg">{PRIORITY_OPTIONS.map(([v, label]) => (
            <button key={v} type="button" className="toggle" aria-pressed={f.priority === v} onClick={() => set('priority', v)}>{label.symbol} {label.word}</button>))}
          </div>
        </fieldset>
        <div className="form-grid">
          <label className="field">Responsible person
            <Select
              ariaLabel="Responsible person"
              value={f.responsible_id}
              options={members.data.map((m) => ({ value: m.id, label: m.name }))}
              onChange={(v) => set('responsible_id', v)}
            />
          </label>
          <fieldset className="field"><legend>Participants</legend>
            <div className="row" style={{ gap: 'var(--space-2)' }}>
              {members.data.filter((m) => m.id !== f.responsible_id).map((m) => (
                <button key={m.id} type="button" className="toggle toggle--pill" aria-pressed={f.participant_ids.includes(m.id)} onClick={() => toggleUser(m.id)}>{m.name}</button>))}
            </div>
          </fieldset>
        </div>
        <fieldset className="field"><legend>Repeats</legend>
          <div className="seg">{RECURRENCE_OPTIONS.map(([v, label]) => (
            <button key={v} type="button" className="toggle" aria-pressed={f.recurrence_type === v} onClick={() => set('recurrence_type', v)}>{label}</button>))}
          </div>
        </fieldset>
        {recurring && <Weekdays value={f.weekdays} onChange={(v) => set('weekdays', v)} />}
        <div className="form-grid">
          <label className="field">{recurring ? 'Starts' : 'Due date'}
            <DatePicker ariaLabel={recurring ? 'Starts' : 'Due date'} min={editing ? undefined : me.today} value={f.start_date} onChange={(v) => set('start_date', v)} />
          </label>
          {f.recurrence_type === 'period' && (
            <label className="field">Ends (included)
              <DatePicker ariaLabel="Ends (included)" min={f.start_date} value={f.end_date} onChange={(v) => set('end_date', v)} />
            </label>
          )}
        </div>
        <div className="summary">{summary}</div>
        {editing && recurring && <p className="hint">Schedule changes only affect days from today. Past work stays as it is. To stop an ongoing task, choose “For a period” and end it today.</p>}
        {error && <p className="error-text" role="alert">{error}</p>}
        <div className="actions">
          <Link to={editing ? `/tasks/${id}` : '/'} className="btn btn--link">Cancel</Link>
          <button type="submit" className="btn btn--primary btn--lg" disabled={busy}>{editing ? 'Save changes' : 'Create task'}</button>
        </div>
      </form>
    </main>
  )
}
