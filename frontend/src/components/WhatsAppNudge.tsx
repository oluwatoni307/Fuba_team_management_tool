import { useEffect, useRef, useState } from 'react'

type Props = {
  label?: string
  text: string
}

export function WhatsAppNudge({ label = 'Copy WhatsApp nudge', text }: Props) {
  const [copied, setCopied] = useState(false)
  const [blocked, setBlocked] = useState(false)
  const timer = useRef<number | null>(null)

  useEffect(() => () => {
    if (timer.current !== null) window.clearTimeout(timer.current)
  }, [])

  useEffect(() => {
    if (timer.current !== null) {
      window.clearTimeout(timer.current)
      timer.current = null
    }
    setCopied(false)
    setBlocked(false)
  }, [text])

  const copy = async () => {
    if (timer.current !== null) {
      window.clearTimeout(timer.current)
      timer.current = null
    }
    try {
      if (!navigator.clipboard?.writeText) throw new Error('Clipboard unavailable')
      await navigator.clipboard.writeText(text)
      setBlocked(false)
      setCopied(true)
      timer.current = window.setTimeout(() => {
        setCopied(false)
        timer.current = null
      }, 2000)
    } catch {
      setCopied(false)
      setBlocked(true)
    }
  }

  return (
    <div className="stack-sm">
      <div className="row">
        <button type="button" className="btn" onClick={copy}>
          {copied ? 'Copied' : label}
        </button>
      </div>
      {blocked && (
        <div className="stack-sm">
          <p className="hint" role="status">Auto-copy blocked — press and hold to copy.</p>
          <textarea
            className="input"
            readOnly
            aria-label={label}
            value={text}
            rows={3}
            onFocus={(e) => e.currentTarget.select()}
          />
        </div>
      )}
    </div>
  )
}
