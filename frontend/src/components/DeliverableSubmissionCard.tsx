import { FormEvent, useState } from 'react'
import { api } from '../api'
import { Select } from './Select'
import { uploadFile } from '../lib/upload'
import type { Occurrence, OccurrenceDeliverable } from '../types'
import { LIMITS } from '../vocab.generated'

interface Props {
  occurrenceId: string
  item: OccurrenceDeliverable
  artifacts: Occurrence['artifacts']
  editable: boolean
  onSaved: (occurrence: Occurrence) => void
  onRefresh: () => void
}

export function DeliverableSubmissionCard({
  occurrenceId, item, artifacts, editable, onSaved, onRefresh,
}: Props) {
  const [text, setText] = useState(item.submission?.text_content ?? '')
  const [url, setUrl] = useState(item.submission?.url ?? '')
  const [artifactId, setArtifactId] = useState(item.submission?.artifact?.id ?? '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const save = async (event: FormEvent) => {
    event.preventDefault()
    setBusy(true); setError(null)
    const body = item.content_type === 'text' ? { text_content: text }
      : item.content_type === 'url' ? { url }
        : { artifact_id: artifactId }
    try {
      const occurrence = await api.put<Occurrence>(
        `/occurrences/${occurrenceId}/deliverables/${item.id}`, body,
      )
      onSaved(occurrence)
    } catch (e) { setError((e as Error).message) }
    setBusy(false)
  }

  const upload = async (file?: File) => {
    if (!file) return
    setBusy(true); setError(null)
    try {
      const artifact = await uploadFile(occurrenceId, file, () => undefined)
      setArtifactId(artifact.id)
      onRefresh()
    } catch (e) { setError((e as Error).message) }
    setBusy(false)
  }

  const submission = item.submission
  return (
    <article className="deliverable-submit">
      <div className="stack-sm">
        <h4>{item.title} <span className="muted small">{item.is_required ? 'Required' : 'Optional'}</span></h4>
        {item.description && <p className="muted">{item.description}</p>}
      </div>
      {submission && (
        <div className="banner banner--info">
          <strong>Current submission</strong>
          {submission.text_content && <p className="submission-text">{submission.text_content}</p>}
          {submission.url && <p><a href={submission.url} target="_blank" rel="noreferrer">{submission.url}</a></p>}
          {submission.artifact && (
            <p><a href={`/api/artifacts/${submission.artifact.id}/download`}>{submission.artifact.file_name}</a></p>
          )}
          <p className="small">Submitted by {submission.submitted_by?.name ?? 'a team member'}</p>
        </div>
      )}
      {!submission && item.is_required && (
        <p className="error-text" role="status">Required before this occurrence can be completed.</p>
      )}
      {editable && (
        <form className="stack-sm" onSubmit={save}>
          {item.content_type === 'text' && (
            <label className="field">Text submission
              <textarea className="input" rows={3} maxLength={LIMITS.description} value={text}
                onChange={(event) => setText(event.target.value)} />
            </label>
          )}
          {item.content_type === 'url' && (
            <label className="field">URL
              <input className="input" type="url" required maxLength={LIMITS.deliverableUrl} value={url}
                onChange={(event) => setUrl(event.target.value)} placeholder="https://" />
            </label>
          )}
          {item.content_type === 'file' && (
            <>
              <label className="field">Use an occurrence file
                <Select ariaLabel={`File submission for ${item.title}`} value={artifactId}
                  options={[
                    { value: '', label: 'Choose a file' },
                    ...artifacts.map((artifact) => ({ value: artifact.id, label: artifact.file_name })),
                  ]}
                  onChange={setArtifactId} />
              </label>
              <label className="field">Or upload a file
                <input className="input" type="file" onChange={(event) => upload(event.target.files?.[0])} />
              </label>
            </>
          )}
          {error && <p className="error-text" role="alert">{error}</p>}
          <div><button className="btn btn--primary" disabled={busy}>
            {busy ? 'Saving…' : submission ? 'Replace submission' : 'Submit'}
          </button></div>
        </form>
      )}
    </article>
  )
}
