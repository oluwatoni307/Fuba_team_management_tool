import { PRIORITY_LABEL, STATUS_LABEL } from '../lib/labels'
import type { Priority, Status } from '../types'

export function StatusPill({ status }: { status: Status }) {
  const { symbol, word } = STATUS_LABEL[status]
  return (
    <span className={`pill pill--${status}`}>
      <span aria-hidden="true">{symbol}</span> {word}
    </span>
  )
}

export function PriorityMark({ priority }: { priority: Priority }) {
  const { symbol, word } = PRIORITY_LABEL[priority]
  return (
    <span className={`prio prio--${priority}`}>
      <span aria-hidden="true">{symbol}</span> {word}
    </span>
  )
}

export function RepeatIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
      <path d="M17 2l4 4-4 4M3 11v-1a4 4 0 0 1 4-4h14M7 22l-4-4 4-4M21 13v1a4 4 0 0 1-4 4H3" />
    </svg>
  )
}
