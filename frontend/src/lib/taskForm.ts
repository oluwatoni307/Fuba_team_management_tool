import type {
  CompletionMode,
  Priority,
  Recurrence,
  TaskDeliverableInput,
  TaskDetail,
} from '../types'

export interface TaskFormValues {
  name: string; description: string; priority: Priority; responsible_id: string; participant_ids: string[]
  recurrence_type: Recurrence; start_date: string; end_date: string; weekdays: number[]; project_id: string
  completion_criteria: string; completion_mode: CompletionMode
  baseline: string; target: string; measurement_unit: string; deliverables: TaskDeliverableInput[]
}

export function fromTask(task: TaskDetail): TaskFormValues {
  return {
    name: task.name, description: task.description, priority: task.priority,
    responsible_id: task.responsible.id, participant_ids: task.participants.map((person) => person.id),
    recurrence_type: task.recurrence_type, start_date: task.start_date,
    end_date: task.end_date ?? '', weekdays: task.weekdays, project_id: task.project?.id ?? '',
    completion_criteria: task.completion_criteria ?? '', completion_mode: task.completion_mode,
    baseline: task.baseline === null ? '' : String(task.baseline),
    target: task.target === null ? '' : String(task.target),
    measurement_unit: task.measurement_unit ?? '', deliverables: task.deliverables,
  }
}
