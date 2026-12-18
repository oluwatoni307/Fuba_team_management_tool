import { FormEvent, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { ErrorBox, Loading } from '../components/States'
import { useLoad } from '../lib/useLoad'
import type { Project } from '../types'
import { LIMITS } from '../vocab.generated'

interface Draft { name: string; description: string }

export function ProjectsPage() {
  const projects = useLoad(() => api.get<Project[]>('/projects'), [])
  const [draft, setDraft] = useState<Draft>({ name: '', description: '' })
  const [editing, setEditing] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const startEdit = (project: Project) => {
    setDraft({ name: project.name, description: project.description })
    setEditing(project.id)
    setError(null)
  }
  const cancelEdit = () => { setEditing(null); setDraft({ name: '', description: '' }) }
  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true); setError(null)
    try {
      if (editing) await api.put(`/projects/${editing}`, draft)
      else await api.post('/projects', draft)
      cancelEdit()
      projects.reload()
    } catch (err) { setError((err as Error).message) }
    setBusy(false)
  }
  const remove = async (project: Project) => {
    if (!window.confirm(`Delete project "${project.name}"?`)) return
    setError(null)
    try { await api.delete(`/projects/${project.id}`); projects.reload() }
    catch (err) { setError((err as Error).message) }
  }

  return (
    <main className="page">
      <div className="stack-sm">
        <h1>Projects</h1>
        <p className="muted">Group related tasks when it helps your team.</p>
      </div>
      <form className="panel form" onSubmit={submit}>
        <h2>{editing ? 'Edit project' : 'New project'}</h2>
        <label className="field">Name
          <input className="input" required maxLength={LIMITS.projectName} value={draft.name}
            onChange={(e) => setDraft({ ...draft, name: e.target.value })} />
        </label>
        <label className="field">Description
          <textarea className="input" rows={2} maxLength={LIMITS.description} value={draft.description}
            onChange={(e) => setDraft({ ...draft, description: e.target.value })} />
        </label>
        {error && <ErrorBox message={error} />}
        <div className="actions">
          {editing && <button className="btn" type="button" onClick={cancelEdit}>Cancel</button>}
          <button className="btn btn--primary" disabled={busy}>{editing ? 'Save project' : 'Create project'}</button>
        </div>
      </form>
      {projects.error && <ErrorBox message={projects.error} onRetry={projects.reload} />}
      {!projects.error && !projects.data && <Loading rows={3} />}
      {projects.data?.length === 0 && <p className="muted">No projects yet. You can also keep tasks ungrouped.</p>}
      {projects.data && projects.data.length > 0 && (
        <div className="project-list">
          {projects.data.map((project) => (
            <article className="project-row" key={project.id}>
              <div className="stack-sm">
                <h2>{project.name}</h2>
                {project.description && <p className="muted">{project.description}</p>}
                <Link to={`/?project_id=${project.id}`} className="small">
                  View {project.task_count} {project.task_count === 1 ? 'task' : 'tasks'}
                </Link>
                {project.task_count > 0 && (
                  <p className="muted small">Reassign or unassign these tasks before deleting the project.</p>
                )}
              </div>
              {project.can_edit && (
                <div className="row">
                  <button className="btn" type="button" onClick={() => startEdit(project)}>Edit</button>
                  <button className="btn btn--danger" type="button" disabled={project.task_count > 0}
                    title={project.task_count ? 'Reassign or unassign tasks before deleting this project.' : undefined}
                    onClick={() => remove(project)}>Delete</button>
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </main>
  )
}
