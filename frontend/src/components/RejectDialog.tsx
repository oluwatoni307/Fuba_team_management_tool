import { useEffect, useRef, useState } from 'react'
import { LIMITS } from '../vocab.generated'

interface Props { open: boolean; busy: boolean; error: string | null; onCancel: () => void; onSubmit: (note: string) => void }

export function RejectDialog({ open, busy, error, onCancel, onSubmit }: Props) {
  const ref = useRef<HTMLDialogElement>(null)
  const [note, setNote] = useState('')

  useEffect(() => {
    const d = ref.current
    if (!d) return
    if (open && !d.open) { setNote(''); d.showModal() }
    if (!open && d.open) d.close()
  }, [open])

  return (
    <dialog ref={ref} onCancel={(e) => { e.preventDefault(); onCancel() }} aria-labelledby="reject-title">
      <form className="stack" onSubmit={(e) => { e.preventDefault(); onSubmit(note.trim()) }}>
        <h3 id="reject-title">Ask for changes</h3>
        <label className="field">
          What needs to change? (required)
          <textarea className="input" rows={4} maxLength={LIMITS.rejectNote} value={note} onChange={(e) => setNote(e.target.value)} />
        </label>
        {error && <p className="error-text" role="alert">{error}</p>}
        <div className="actions">
          <button type="button" className="btn" onClick={onCancel}>Cancel</button>
          <button type="submit" className="btn btn--danger" disabled={!note.trim() || busy}>Reject work</button>
        </div>
      </form>
    </dialog>
  )
}
