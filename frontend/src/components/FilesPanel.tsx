import { DragEvent, FormEvent, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { fileSize } from '../lib/format'
import { uploadFile } from '../lib/upload'
import type { Artifact, Asset, AssetCategory, Occurrence, User } from '../types'
import { Select } from './Select'

interface Job { key: number; name: string; pct: number; error: string | null }
const IMAGE = /^image\/(png|jpeg|gif|webp)$/
const CATS = [
  { value: 'brand', label: 'Brand' }, { value: 'template', label: 'Template' },
  { value: 'sop', label: 'SOP' }, { value: 'media', label: 'Media' },
  { value: 'output', label: 'Output' }, { value: 'other', label: 'Other' },
]

export function FilesPanel({ occ, onChanged }: { occ: Occurrence; onChanged: () => void }) {
  const { me } = useAuth()
  const [jobs, setJobs] = useState<Job[]>([])
  const [over, setOver] = useState(false)
  const [openArt, setOpenArt] = useState<Artifact | null>(null)
  const [members, setMembers] = useState<User[]>([])
  const [existing, setExisting] = useState<Asset[]>([])
  const [title, setTitle] = useState('')
  const [category, setCategory] = useState<AssetCategory>('output')
  const [ownerId, setOwnerId] = useState('')
  const [note, setNote] = useState('')
  const [replacesId, setReplacesId] = useState('')
  const [promoBusy, setPromoBusy] = useState(false)
  const [promoErr, setPromoErr] = useState<string | null>(null)
  const [promoted, setPromoted] = useState<Record<string, Asset>>({})
  const input = useRef<HTMLInputElement>(null)
  const counter = useRef(0)

  const patch = (key: number, p: Partial<Job>) => setJobs((js) => js.map((j) => (j.key === key ? { ...j, ...p } : j)))
  const add = (files: FileList | File[]) => {
    Array.from(files).forEach((file) => {
      const key = ++counter.current
      setJobs((js) => [...js, { key, name: file.name, pct: 0, error: null }])
      uploadFile(occ.id, file, (pct) => patch(key, { pct })).then(
        () => { setJobs((js) => js.filter((j) => j.key !== key)); onChanged() },
        (e: Error) => patch(key, { error: e.message }),
      )
    })
  }
  const openPromote = (a: Artifact) => {
    if (openArt?.id === a.id) { setOpenArt(null); return }
    setOpenArt(a); setTitle(a.file_name); setCategory('output')
    setOwnerId(me?.id ?? ''); setNote(''); setReplacesId(''); setPromoErr(null)
    if (!members.length) api.get<User[]>('/members').then(setMembers).catch((e: Error) => setPromoErr(e.message))
    api.get<Asset[]>('/assets?status=approved').then(setExisting).catch((e: Error) => setPromoErr(e.message))
  }
  const submitPromote = async (e: FormEvent) => {
    e.preventDefault()
    if (!openArt) return
    setPromoBusy(true); setPromoErr(null)
    try {
      const created = await api.post<Asset>('/assets/promote', {
        artifact_id: openArt.id, title, category, owner_id: ownerId || me?.id,
        usage_note: note, replaces_id: replacesId || null,
      })
      setPromoted((m) => ({ ...m, [openArt.id]: created }))
      setOpenArt(null)
    } catch (err) { setPromoErr((err as Error).message) }
    setPromoBusy(false)
  }
  const onDrop = (e: DragEvent) => { e.preventDefault(); setOver(false); add(e.dataTransfer.files) }

  return (
    <section className="stack-sm" aria-label="Files">
      <h3>Files ({occ.artifacts.length})</h3>
      <div className="files">
        {occ.artifacts.map((a) => (
          <div key={a.id} className="file">
            <a href={`/api/artifacts/${a.id}/download`}>
              <div className="file__thumb">
                {IMAGE.test(a.file_type)
                  ? <img src={`/api/artifacts/${a.id}/download?inline=true`} alt="" loading="lazy" />
                  : <span aria-hidden="true">{(a.file_name.split('.').pop() ?? 'FILE').toUpperCase().slice(0, 4)}</span>}
              </div>
              <div className="file__info">
                <div className="ellipsis" style={{ fontWeight: 'var(--weight-semi)' }}>{a.file_name}</div>
                <div className="muted small">{a.uploaded_by?.name ?? 'Someone'} · {fileSize(a.size)}</div>
              </div>
            </a>
            <div className="row" style={{ padding: '0 var(--space-3) var(--space-3)', justifyContent: 'space-between' }}>
              {promoted[a.id]
                ? <Link className="small" to={`/assets/${promoted[a.id].id}`}>Promoted · View asset</Link>
                : <button type="button" className="btn btn--link small" onClick={() => openPromote(a)}>{openArt?.id === a.id ? 'Close' : 'Promote'}</button>}
            </div>
          </div>
        ))}
        <button
          type="button" className={`drop${over ? ' drop--over' : ''}`}
          onClick={() => input.current?.click()}
          onDragOver={(e) => { e.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)} onDrop={onDrop}
        >
          + Add files
          <span className="muted small" style={{ fontWeight: 400 }}>or drop them here</span>
        </button>
        <input ref={input} type="file" multiple hidden onChange={(e) => { if (e.target.files) add(e.target.files); e.target.value = '' }} />
      </div>
      {openArt && (
        <form className="panel form" onSubmit={submitPromote} aria-label="Promote file to assets">
          <h4>Promote {openArt.file_name}</h4>
          <label className="field">Title<input className="input" required maxLength={160} value={title} onChange={(e) => setTitle(e.target.value)} /></label>
          <div className="row">
            <label className="field" style={{ flex: 1 }}>Category<Select value={category} options={CATS} onChange={(v) => setCategory(v as AssetCategory)} ariaLabel="Category" /></label>
            <label className="field" style={{ flex: 1 }}>Owner<Select value={ownerId} options={members.map((u) => ({ value: u.id, label: u.name }))} onChange={setOwnerId} ariaLabel="Owner" /></label>
          </div>
          <label className="field">Usage note<input className="input" maxLength={280} value={note} onChange={(e) => setNote(e.target.value)} /></label>
          <label className="field">Replaces existing asset (optional)<Select value={replacesId} options={[{ value: '', label: 'None' }, ...existing.map((x) => ({ value: x.id, label: x.title }))]} onChange={setReplacesId} ariaLabel="Replaces asset" /></label>
          {promoErr && <div className="error-text" role="alert">{promoErr}</div>}
          <div className="actions">
            <button type="button" className="btn" onClick={() => setOpenArt(null)}>Cancel</button>
            <button type="submit" className="btn btn--primary" disabled={promoBusy}>{promoBusy ? 'Promoting…' : 'Promote'}</button>
          </div>
        </form>
      )}
      {jobs.map((j) => (
        <div key={j.key} className="stack-sm" style={{ gap: 'var(--space-1)' }}>
          <div><b>{j.name}</b> · {j.error ? '' : `${j.pct}%`}</div>
          {j.error
            ? <div className="error-text" role="alert">{j.error}</div>
            : <div className="bar" role="progressbar" aria-valuenow={j.pct} aria-valuemin={0} aria-valuemax={100} aria-label={`Uploading ${j.name}`}><span style={{ width: `${j.pct}%` }} /></div>}
        </div>
      ))}
    </section>
  )
}
