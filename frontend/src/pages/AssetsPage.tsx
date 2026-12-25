import { FormEvent, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { Select } from '../components/Select'
import { EmptyBox, ErrorBox, Loading } from '../components/States'
import { useLoad } from '../lib/useLoad'
import type { Asset, AssetCategory, AssetStatus, User } from '../types'

const CATS: { value: AssetCategory; label: string }[] = [
  { value: 'brand', label: 'Brand' }, { value: 'template', label: 'Template' },
  { value: 'sop', label: 'SOP' }, { value: 'media', label: 'Media' },
  { value: 'output', label: 'Output' }, { value: 'other', label: 'Other' },
]
const CAT_LABEL = Object.fromEntries(CATS.map((c) => [c.value, c.label])) as Record<AssetCategory, string>
const EMPTY_DRAFT = { title: '', category: 'brand' as AssetCategory, owner_id: '', usage_note: '', external_url: '' }

export function AssetsPage() {
  const { id } = useParams()
  const { me } = useAuth()
  const [status, setStatus] = useState<AssetStatus>('approved')
  const [category, setCategory] = useState('')
  const [q, setQ] = useState('')
  const [adding, setAdding] = useState(false)
  const [draft, setDraft] = useState(EMPTY_DRAFT)
  const [formErr, setFormErr] = useState<string | null>(null)
  const [actionErr, setActionErr] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)
  const [copiedId, setCopiedId] = useState<string | null>(null)
  const [manual, setManual] = useState<{ id: string; url: string } | null>(null)

  const qs = new URLSearchParams({ status, ...(category ? { category } : {}), ...(q.trim() ? { q: q.trim() } : {}) })
  const list = useLoad(() => (id ? Promise.resolve([] as Asset[]) : api.get<Asset[]>(`/assets?${qs}`)), [id, status, category, q])
  const one = useLoad(() => (id ? api.get<Asset>(`/assets/${id}`) : Promise.resolve(null)), [id])
  const members = useLoad(() => api.get<User[]>('/members'), [])
  const set = <K extends keyof typeof draft>(k: K, v: (typeof draft)[K]) => setDraft((d) => ({ ...d, [k]: v }))

  const copyLink = async (assetId: string) => {
    const url = `${window.location.origin}/assets/${assetId}`
    setManual(null)
    try { await navigator.clipboard.writeText(url); setCopiedId(assetId); setTimeout(() => setCopiedId((c) => (c === assetId ? null : c)), 2000) }
    catch { setManual({ id: assetId, url }) }
  }
  const toggleStatus = async (a: Asset) => {
    setBusyId(a.id); setActionErr(null)
    try { await api.patch(`/assets/${a.id}`, { status: a.status === 'approved' ? 'archived' : 'approved' }); id ? one.reload() : list.reload() }
    catch (e) { setActionErr((e as Error).message) }
    setBusyId(null)
  }
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setBusyId('new'); setFormErr(null)
    try { await api.post('/assets', { ...draft, owner_id: draft.owner_id || me?.id || members.data?.[0]?.id }); setDraft(EMPTY_DRAFT); setAdding(false); setStatus('approved'); list.reload() }
    catch (err) { setFormErr((err as Error).message) }
    setBusyId(null)
  }
  const superseded = (a: Asset) => a.replaced_by && <div className="banner banner--wait" role="status">Superseded by <Link to={`/assets/${a.replaced_by.id}`}><b>{a.replaced_by.title}</b></Link></div>
  const actions = (a: Asset) => (
    <div className="row">
      {a.external_url && <a className="btn" href={a.external_url} target="_blank" rel="noreferrer">Open ↗</a>}
      {a.artifact && <a className="btn" href={`/api/artifacts/${a.artifact.id}/download`}>Download</a>}
      <button type="button" className="btn" onClick={() => copyLink(a.id)}>{copiedId === a.id ? 'Copied' : 'Copy link'}</button>
      <button type="button" className="btn" disabled={busyId === a.id} onClick={() => toggleStatus(a)}>
        {busyId === a.id ? 'Saving…' : a.status === 'approved' ? 'Archive' : 'Restore'}
      </button>
    </div>
  )
  const manualInput = (a: Asset) => manual?.id === a.id && (
    <input className="input small" readOnly value={manual.url} aria-label="Copy asset link manually" onFocus={(e) => e.currentTarget.select()} />
  )

  if (id) {
    const a = one.data
    return (
      <main className="page">
        <Link to="/assets" className="btn btn--link">← All assets</Link>
        {one.error && <ErrorBox message={one.error} onRetry={one.reload} />}
        {!one.error && !a && <Loading rows={3} />}
        {a && (
          <section className="panel stack">
            {superseded(a)}
            <div className="row" style={{ justifyContent: 'space-between' }}>
              <h1>{a.title}</h1>
              <span className={`pill pill--${a.status === 'approved' ? 'approved' : 'pending'}`}>{a.status}</span>
            </div>
            <div className="row muted small">
              <span>{CAT_LABEL[a.category]}</span><span>Owner: {a.owner?.name ?? '—'}</span>
              {a.promoted_by && <span>Promoted by: {a.promoted_by.name}</span>}
            </div>
            {a.usage_note && <p>{a.usage_note}</p>}
            {actionErr && <ErrorBox message={actionErr} />}
            {actions(a)}
            {manualInput(a)}
          </section>
        )}
      </main>
    )
  }

  const rows = list.data ?? []
  const filtered = Boolean(category || q.trim())
  return (
    <main className="page">
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <div className="stack-sm"><h1>Assets</h1><p className="muted">Approved team files and links, ready to reuse.</p></div>
        <button type="button" className="btn btn--primary" onClick={() => setAdding((v) => !v)}>{adding ? 'Cancel' : '+ Add asset'}</button>
      </div>
      {adding && (
        <form className="panel form" onSubmit={submit}>
          <h2>Add external asset</h2>
          <label className="field">Title<input className="input" required maxLength={160} value={draft.title} onChange={(e) => set('title', e.target.value)} /></label>
          <div className="row">
            <label className="field" style={{ flex: 1 }}>Category<Select value={draft.category} options={CATS} onChange={(v) => set('category', v as AssetCategory)} ariaLabel="Asset category" /></label>
            <label className="field" style={{ flex: 1 }}>Owner<Select value={draft.owner_id || me?.id || ''} options={(members.data ?? []).map((u) => ({ value: u.id, label: u.name }))} onChange={(v) => set('owner_id', v)} ariaLabel="Asset owner" /></label>
          </div>
          <label className="field">External URL<input className="input" type="url" required maxLength={1000} placeholder="https://" value={draft.external_url} onChange={(e) => set('external_url', e.target.value)} /></label>
          <label className="field">Usage note<input className="input" maxLength={280} value={draft.usage_note} onChange={(e) => set('usage_note', e.target.value)} /></label>
          {formErr && <ErrorBox message={formErr} />}
          <div className="actions"><button type="submit" className="btn btn--primary" disabled={busyId === 'new'}>{busyId === 'new' ? 'Saving…' : 'Save asset'}</button></div>
        </form>
      )}
      <div className="row">
        <div className="row" role="group" aria-label="Asset status">
          {(['approved', 'archived'] as AssetStatus[]).map((s) => (
            <button key={s} type="button" className={`btn${status === s ? ' btn--primary' : ''}`} onClick={() => setStatus(s)}>{s === 'approved' ? 'Approved' : 'Archived'}</button>
          ))}
        </div>
        <Select value={category} options={[{ value: '', label: 'All categories' }, ...CATS]} onChange={setCategory} ariaLabel="Filter by category" />
        <input className="input" style={{ flex: 1 }} placeholder="Search title or note…" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search assets" />
      </div>
      {actionErr && <ErrorBox message={actionErr} />}
      {list.error && <ErrorBox message={list.error} onRetry={list.reload} />}
      {!list.error && !list.data && <Loading rows={3} />}
      {list.data && rows.length === 0 && <EmptyBox>{filtered ? 'No assets match your current filters.' : `No ${status} assets yet. Add a link or promote a file from any task.`}</EmptyBox>}
      {rows.length > 0 && (
        <div className="table-wrap"><table className="task-table">
          <thead><tr><th>Asset</th><th>Category</th><th>Owner</th><th>Actions</th></tr></thead>
          <tbody>{rows.map((a) => (
            <tr key={a.id}>
              <td><div className="stack-sm"><Link to={`/assets/${a.id}`} className="task-table__title">{a.title}</Link>{a.usage_note && <span className="muted small">{a.usage_note}</span>}{superseded(a)}{manualInput(a)}</div></td>
              <td><span className="pill pill--upcoming">{CAT_LABEL[a.category]}</span></td>
              <td>{a.owner?.name ?? '—'}</td><td>{actions(a)}</td>
            </tr>
          ))}</tbody>
        </table></div>
      )}
    </main>
  )
}
