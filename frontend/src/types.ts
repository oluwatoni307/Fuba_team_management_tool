import type {
  COMPLETION_MODES,
  DELIVERABLE_CONTENT_TYPES,
  PRIORITIES,
  RECURRENCES,
  STATUSES,
} from './vocab.generated'

// Derived from the backend's vocabulary, never typed out a second time.
export type Status = (typeof STATUSES)[number]
export type Priority = (typeof PRIORITIES)[number]
export type Recurrence = (typeof RECURRENCES)[number]
export type CompletionMode = (typeof COMPLETION_MODES)[number]
export type DeliverableContentType = (typeof DELIVERABLE_CONTENT_TYPES)[number]

export interface TaskDeliverable {
  id: string
  title: string
  description: string
  content_type: DeliverableContentType
  is_required: boolean
  position: number
}

export type TaskDeliverableInput = Omit<TaskDeliverable, 'id' | 'position'> & { id?: string }
export interface OccurrenceDeliverable extends TaskDeliverable {
  source_deliverable_id: string | null
  submission: DeliverableSubmission | null
}

export interface User { id: string; name: string; email: string }
export interface DeliverableSubmission {
  id: string; text_content: string | null; url: string | null
  artifact: Pick<Artifact, 'id' | 'file_name' | 'file_type' | 'size'> | null
  submitted_by: User | null; created_at: string; updated_at: string
}
export interface ProjectSummary { id: string; name: string }
export interface Project extends ProjectSummary {
  description: string; created_by: string; created_at: string; updated_at: string
  task_count: number; can_edit: boolean
}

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
  project: ProjectSummary | null
  creator_id: string; responsible: User; people_count: number
  status: Status; current_date: string | null
  file_count: number; comment_count: number
  older_open: number; awaiting_count: number
}

export interface TaskDetail extends Schedule {
  id: string; name: string; description: string; priority: Priority
  project: ProjectSummary | null
  completion_criteria: string | null; completion_mode: CompletionMode
  baseline: number | null; target: number | null; measurement_unit: string | null
  deliverables: TaskDeliverable[]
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
  completion_mode: CompletionMode; completion_criteria: string | null
  deliverables: OccurrenceDeliverable[]
  missing_required_deliverable_ids: string[]
  completed_by: User | null; completed_at: string | null
  approved_by: User | null; approved_at: string | null
  can_complete: boolean; can_review: boolean; creator: User
  artifacts: Artifact[]; comments: Comment[]; events: OccEvent[]
}

export interface HistoryItem {
  id: string; scheduled_date: string; status: Status; file_count: number; comment_count: number
}

export type AssetCategory = 'brand' | 'template' | 'sop' | 'media' | 'output' | 'other'
export type AssetStatus = 'approved' | 'archived'
export interface Asset {
  id: string; title: string; category: AssetCategory; status: AssetStatus
  owner: User | null; usage_note: string; external_url: string | null
  artifact: Pick<Artifact, 'id' | 'file_name' | 'file_type' | 'size'> | null
  promoted_by: User | null; replaced_by: { id: string; title: string } | null
  created_at: string; updated_at: string; archived_at: string | null
}
