import { PRIORITY_LABEL, STATUS_LABEL } from '../lib/labels'
import type { Priority, Status } from '../types'

function StatusIcon({ status }: { status: Status }) {
  const shared = { className: 'pill__icon', viewBox: '0 0 16 16', fill: 'none', stroke: 'currentColor', strokeWidth: 1.75, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const, 'aria-hidden': true as const }
  switch (status) {
    case 'pending':
      return <svg {...shared}><circle cx="8" cy="8" r="5.5" /></svg>
    case 'awaiting':
      return <svg {...shared}><circle cx="8" cy="8" r="5.5" /><path d="M8 5v3l2 1.5" /></svg>
    case 'approved':
      return <svg {...shared}><path d="M3.5 8.5l3 3 6-6.5" /></svg>
    case 'rejected':
      return <svg {...shared}><path d="M5 4L2.5 6.5 5 9" /><path d="M3 6.5h6.5a3.5 3.5 0 1 1 0 7H7" /></svg>
    case 'completed':
      return <svg {...shared}><rect x="2.5" y="2.5" width="11" height="11" rx="2.5" /><path d="M5.5 8.2l1.8 1.8 3.2-3.6" /></svg>
    case 'upcoming':
      return <svg {...shared}><circle cx="8" cy="8" r="5.5" strokeDasharray="2.5 2.5" /></svg>
  }
}

export function StatusPill({ status }: { status: Status }) {
  const { word } = STATUS_LABEL[status]
  return (
    <span className={`pill pill--${status}`}>
      <StatusIcon status={status} />
      <span>{word}</span>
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
