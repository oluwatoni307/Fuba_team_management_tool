import type { PRIORITIES, RECURRENCES, STATUSES } from './vocab.generated'

// Derived from the backend's vocabulary, never typed out a second time.
export type Status = (typeof STATUSES)[number]
export type Priority = (typeof PRIORITIES)[number]
export type Recurrence = (typeof RECURRENCES)[number]

export interface User { id: string; name: string; email: string }

export interface Me extends User {
  team: { id: string; name: string; timezone: string }
  today: string
  is_team_creator: boolean
}

export interface Schedule {
  recurrence_type: Recurrence
  start_date: string
  end_date: string | null
  weekdays: number[]
}

export interface Card extends Schedule {
  id: string; name: string; description: string; priority: Priority
  creator_id: string; responsible: User; people_count: number
  status: Status; current_date: string | null
  file_count: number; comment_count: number
  older_open: number; awaiting_count: number
}

export interface TaskDetail extends Schedule {
  id: string; name: string; description: string; priority: Priority
  creator: User; responsible: User; participants: User[]
  current_occurrence_id: string | null; can_edit: boolean
}

export interface Artifact {
  id: string; file_name: string; file_type: string; size: number
  uploaded_by: User | null; created_at: string
}
export interface Comment { id: string; author: User | null; content: string; created_at: string }
export interface OccEvent { id: string; type: 'completed' | 'approved' | 'rejected'; note: string; actor: User | null; created_at: string }

export interface Occurrence {
  id: string; task_id: string; scheduled_date: string; status: Status
  work_status: string; approval_status: string
  completed_by: User | null; completed_at: string | null
  approved_by: User | null; approved_at: string | null
  can_complete: boolean; can_review: boolean; creator: User
  artifacts: Artifact[]; comments: Comment[]; events: OccEvent[]
}

export interface HistoryItem {
  id: string; scheduled_date: string; status: Status; file_count: number; comment_count: number
}
