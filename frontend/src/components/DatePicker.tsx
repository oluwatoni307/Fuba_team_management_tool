import { useEffect, useRef, useState } from 'react'
import { shortDate } from '../lib/format'

interface Props {
  value: string
  min?: string
  onChange: (iso: string) => void
  ariaLabel?: string
}

const WEEKDAYS = ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su']

function toIso(y: number, m: number, d: number): string {
  return `${y}-${String(m + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`
}

function parseMonth(iso: string): [number, number] {
  const [y, m] = iso.split('-').map(Number)
  if (y && m) return [y, m - 1]
  const now = new Date()
  return [now.getFullYear(), now.getMonth()]
}

/** Material 3 calendar popover replacing OS-default <input type="date">. */
export function DatePicker({ value, min, onChange, ariaLabel }: Props) {
  const [open, setOpen] = useState(false)
  const [ym, setYm] = useState<[number, number]>(() => parseMonth(value || min || ''))
  const root = useRef<HTMLDivElement>(null)
  const trigger = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    if (open) setYm(parseMonth(value || min || ''))
  }, [open, value, min])

  useEffect(() => {
    if (!open) return
    const onDown = (e: MouseEvent) => {
      if (root.current && !root.current.contains(e.target as Node)) setOpen(false)
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false)
    }
    document.addEventListener('mousedown', onDown)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onDown)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  const [year, month] = ym
  const firstDow = (new Date(year, month, 1).getDay() + 6) % 7
  const daysInMonth = new Date(year, month + 1, 0).getDate()
  const monthLabel = new Date(year, month, 1).toLocaleString('en-GB', { month: 'long', year: 'numeric' })
  const todayIso = new Date().toISOString().slice(0, 10)

  const shift = (delta: number) => {
    const d = new Date(year, month + delta, 1)
    setYm([d.getFullYear(), d.getMonth()])
  }

  return (
    <div className="m3-select" ref={root}>
      <button
        type="button"
        className="input m3-select__btn"
        aria-label={ariaLabel}
        aria-expanded={open}
        ref={trigger}
        onClick={() => setOpen((v) => !v)}
        onKeyDown={(e) => {
          if (e.key === 'ArrowDown' || e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            setOpen(true)
          }
        }}
      >
        <span className={value ? '' : 'muted'}>{value ? shortDate(value) : 'Select date'}</span>
        <svg className="m3-select__icon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <rect x="3" y="4" width="18" height="18" rx="3" />
          <path d="M16 2v4M8 2v4M3 10h18" />
        </svg>
      </button>
      {open && (
        <div
          className="m3-calendar"
          role="dialog"
          aria-label={ariaLabel || 'Choose date'}
          onKeyDown={(e) => {
            if (e.key === 'Escape') {
              e.preventDefault()
              setOpen(false)
              trigger.current?.focus()
              return
            }
            if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home', 'End'].includes(e.key)) return
            const buttons = Array.from(root.current?.querySelectorAll<HTMLButtonElement>('.m3-cal__day:not(:disabled)') ?? [])
            const index = buttons.findIndex((button) => button === document.activeElement)
            if (index < 0) return
            const delta = e.key === 'ArrowLeft' ? -1 : e.key === 'ArrowRight' ? 1 : e.key === 'ArrowUp' ? -7 : e.key === 'ArrowDown' ? 7 : 0
            e.preventDefault()
            const next = e.key === 'Home' ? 0 : e.key === 'End' ? buttons.length - 1 : Math.max(0, Math.min(buttons.length - 1, index + delta))
            buttons[next]?.focus()
          }}
        >
          <div className="m3-cal__head">
            <button type="button" className="m3-cal__nav" aria-label="Previous month" onClick={() => shift(-1)}>‹</button>
            <span className="m3-cal__title">{monthLabel}</span>
            <button type="button" className="m3-cal__nav" aria-label="Next month" onClick={() => shift(1)}>›</button>
          </div>
          <div className="m3-cal__grid">
            {WEEKDAYS.map((w) => <span key={w} className="m3-cal__wk">{w}</span>)}
            {Array.from({ length: firstDow }, (_, i) => <span key={`e${i}`} />)}
            {Array.from({ length: daysInMonth }, (_, i) => {
              const day = i + 1
              const iso = toIso(year, month, day)
              const disabled = Boolean(min && iso < min)
              const selected = iso === value
              const isToday = iso === todayIso
              return (
                <button
                  key={iso}
                  type="button"
                  disabled={disabled}
                  className={`m3-cal__day${selected ? ' is-selected' : ''}${isToday ? ' is-today' : ''}`}
                  onClick={() => { onChange(iso); setOpen(false) }}
                >
                  {day}
                </button>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
