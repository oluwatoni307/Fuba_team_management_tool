import { useEffect, useRef, useState } from 'react'

export interface SelectOption {
  value: string
  label: string
}

interface Props {
  value: string
  options: SelectOption[]
  onChange: (value: string) => void
  ariaLabel?: string
}

/** Material 3 tonal dropdown menu replacing OS-default <select> popups. */
export function Select({ value, options, onChange, ariaLabel }: Props) {
  const [open, setOpen] = useState(false)
  const root = useRef<HTMLDivElement>(null)
  const trigger = useRef<HTMLButtonElement>(null)
  const optionRefs = useRef<Array<HTMLButtonElement | null>>([])
  const current = options.find((o) => o.value === value) ?? options[0]

  const closeMenu = (restoreFocus: boolean) => {
    setOpen(false)
    if (restoreFocus) requestAnimationFrame(() => trigger.current?.focus())
  }

  useEffect(() => {
    if (!open) return
    const onDown = (e: MouseEvent) => {
      if (root.current && !root.current.contains(e.target as Node)) setOpen(false)
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') closeMenu(true)
    }
    document.addEventListener('mousedown', onDown)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onDown)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  useEffect(() => {
    if (!open) return
    const index = options.findIndex((o) => o.value === value)
    requestAnimationFrame(() => optionRefs.current[Math.max(index, 0)]?.focus())
  }, [open, options, value])

  return (
    <div className="m3-select" ref={root}>
      <button
        type="button"
        className="input m3-select__btn"
        aria-label={ariaLabel}
        aria-haspopup="listbox"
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
        <span className="ellipsis">{current?.label ?? ''}</span>
        <svg className={`m3-select__icon${open ? ' is-open' : ''}`} width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <path d="M6 9l6 6 6-6" />
        </svg>
      </button>
      {open && (
        <ul
          className="m3-menu"
          role="listbox"
          aria-label={ariaLabel}
          onKeyDown={(e) => {
            const index = optionRefs.current.findIndex((item) => item === document.activeElement)
            let next = index
            if (e.key === 'ArrowDown') next = Math.min(options.length - 1, index + 1)
            else if (e.key === 'ArrowUp') next = Math.max(0, index - 1)
            else if (e.key === 'Home') next = 0
            else if (e.key === 'End') next = options.length - 1
            else if (e.key === 'Escape') {
              e.preventDefault()
              closeMenu(true)
              return
            } else return
            e.preventDefault()
            optionRefs.current[next]?.focus()
          }}
        >
          {options.map((o, index) => (
            <li key={o.value} role="presentation">
              <button
                type="button"
                role="option"
                aria-selected={o.value === value}
                ref={(node) => { optionRefs.current[index] = node }}
                className={`m3-menu__item${o.value === value ? ' is-active' : ''}`}
                onClick={() => { onChange(o.value); closeMenu(true) }}
              >
                <span className="ellipsis">{o.label}</span>
                {o.value === value && <span aria-hidden="true">✓</span>}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
