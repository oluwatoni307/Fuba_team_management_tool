// The one place that owns the words and symbols shown for backend vocabulary.
// Each table is typed on the generated vocabulary, so adding a status, priority
// or repeat type on the backend breaks the build here until it gets a label.
import type { Priority, Recurrence, Status } from '../types'
import { PRIORITIES, RECURRENCES } from '../vocab.generated'

export const STATUS_LABEL: Record<Status, { symbol: string; word: string }> = {
  pending: { symbol: '○', word: 'Pending' },
  awaiting: { symbol: '◷', word: 'Awaiting approval' },
  approved: { symbol: '✓', word: 'Approved' },
  rejected: { symbol: '↺', word: 'Rejected' },
  completed: { symbol: '✓', word: 'Completed' },
  upcoming: { symbol: '◌', word: 'Upcoming' },
}

export const COMPLETION_MODE_LABEL = {
  review_required: 'Submit for creator review',
  confirmation_only: 'Complete without review',
} as const

export const PRIORITY_LABEL: Record<Priority, { symbol: string; word: string }> = {
  low: { symbol: '▮▯▯', word: 'Low' },
  medium: { symbol: '▮▮▯', word: 'Medium' },
  high: { symbol: '▮▮▮', word: 'High' },
}

export const RECURRENCE_LABEL: Record<Recurrence, string> = {
  one_time: 'One time',
  permanent: 'Ongoing',
  period: 'For a period',
}

// Option lists for forms, in the order the backend defines them.
export const PRIORITY_OPTIONS = PRIORITIES.map((v) => [v, PRIORITY_LABEL[v]] as const)
export const RECURRENCE_OPTIONS = RECURRENCES.map((v) => [v, RECURRENCE_LABEL[v]] as const)
