// Generated from backend/app/rules.py and policy.py. Do not edit by hand.
// Run: python backend/scripts/export_vocab.py
export const PRIORITIES = ['low', 'medium', 'high'] as const
export const RECURRENCES = ['one_time', 'permanent', 'period'] as const
export const STATUSES = ['pending', 'awaiting', 'approved', 'rejected', 'upcoming'] as const
export const LIMITS = {
  taskName: 120,
  description: 4000,
  comment: 4000,
  rejectNote: 2000,
  userName: 80,
  passwordMin: 10,
  historyPage: 30,
} as const
