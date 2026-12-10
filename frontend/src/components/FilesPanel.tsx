import { DragEvent, useRef, useState } from 'react'
import { fileSize } from '../lib/format'
import { uploadFile } from '../lib/upload'
import type { Occurrence } from '../types'

interface Job { key: number; name: string; pct: number; error: string | null }
const IMAGE = /^image\/(png|jpeg|gif|webp)$/

export function FilesPanel({ occ, onChanged }: { occ: Occurrence; onChanged: () => void }) {
  const [jobs, setJobs] = useState<Job[]>([])
  const [over, setOver] = useState(false)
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

  const onDrop = (e: DragEvent) => { e.preventDefault(); setOver(false); add(e.dataTransfer.files) }

  return (
    <section className="stack-sm" aria-label="Files">
      <h3>Files ({occ.artifacts.length})</h3>
      <div className="files">
        {occ.artifacts.map((a) => (
          <a key={a.id} className="file" href={`/api/artifacts/${a.id}/download`}>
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
