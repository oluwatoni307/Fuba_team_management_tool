import { Select } from './Select'
import type { CompletionMode, DeliverableContentType, Project, TaskDeliverableInput } from '../types'
import type { TaskFormValues } from '../lib/taskForm'
import { COMPLETION_MODE_LABEL } from '../lib/labels'
import { LIMITS } from '../vocab.generated'

interface Props {
  value: TaskFormValues
  projects: Project[]
  onChange: <K extends keyof TaskFormValues>(key: K, value: TaskFormValues[K]) => void
  onSaveDeliverables?: () => void
  savingDeliverables?: boolean
}

const CONTENT_TYPES: { value: DeliverableContentType; label: string }[] = [
  { value: 'text', label: 'Text' }, { value: 'url', label: 'URL or link' }, { value: 'file', label: 'File' },
]

export function TaskAdditionalFields({
  value, projects, onChange, onSaveDeliverables, savingDeliverables = false,
}: Props) {
  const setMode = (mode: CompletionMode) => onChange('completion_mode', mode)
  const updateDeliverable = (index: number, patch: Partial<TaskDeliverableInput>) => {
    onChange('deliverables', value.deliverables.map((item, i) => i === index ? { ...item, ...patch } : item))
  }
  const moveDeliverable = (index: number, step: number) => {
    const items = [...value.deliverables]
    const [item] = items.splice(index, 1)
    items.splice(index + step, 0, item)
    onChange('deliverables', items)
  }
  return (
    <details className="additional">
      <summary>Additional details</summary>
      <label className="field">Completion criteria
        <textarea className="input" rows={3} maxLength={LIMITS.completionCriteria}
          value={value.completion_criteria} onChange={(e) => onChange('completion_criteria', e.target.value)} />
        <span className="hint">Describe what successful completion means.</span>
      </label>
      <fieldset className="field"><legend>Completion</legend>
        <div className="seg">
          <button type="button" className="toggle" aria-pressed={value.completion_mode === 'review_required'}
            onClick={() => setMode('review_required')}>{COMPLETION_MODE_LABEL.review_required}</button>
          <button type="button" className="toggle" aria-pressed={value.completion_mode === 'confirmation_only'}
            onClick={() => setMode('confirmation_only')}>{COMPLETION_MODE_LABEL.confirmation_only}</button>
        </div>
        <span className="hint">Review-required is the default. Choose confirmation-only when creator approval is not needed.</span>
      </fieldset>
      <fieldset className="field"><legend>Measurement (optional)</legend>
        <div className="form-grid">
          <label className="field">Baseline
            <input className="input" type="number" step="0.01" value={value.baseline}
              onChange={(e) => onChange('baseline', e.target.value)} />
          </label>
          <label className="field">Target
            <input className="input" type="number" step="0.01" value={value.target}
              onChange={(e) => onChange('target', e.target.value)} />
          </label>
          <label className="field">Unit
            <input className="input" maxLength={LIMITS.measurementUnit} value={value.measurement_unit}
              onChange={(e) => onChange('measurement_unit', e.target.value)} placeholder="e.g. registrations" />
          </label>
        </div>
      </fieldset>
      <section className="stack-sm" aria-labelledby="deliverables-heading">
        <h3 id="deliverables-heading">Expected deliverables</h3>
        <p className="hint">Define outputs for each occurrence. Existing occurrence expectations stay unchanged.</p>
        {onSaveDeliverables && (
          <p className="hint">Save deliverables separately from other task changes.</p>
        )}
        {value.deliverables.map((item, index) => (
          <div className="deliverable-edit" key={item.id ?? `new-${index}`}>
            <label className="field">Title
              <input className="input" required maxLength={LIMITS.deliverableTitle} value={item.title}
                onChange={(e) => updateDeliverable(index, { title: e.target.value })} />
            </label>
            <label className="field">Instructions
              <textarea className="input" rows={2} maxLength={LIMITS.description} value={item.description}
                onChange={(e) => updateDeliverable(index, { description: e.target.value })} />
            </label>
            <div className="form-grid">
              <label className="field">Accepted output
                <Select ariaLabel={`Output type for ${item.title || `deliverable ${index + 1}`}`}
                  value={item.content_type}
                  options={CONTENT_TYPES.map((type) => ({ value: type.value, label: type.label }))}
                  onChange={(type) => {
                    const selected = CONTENT_TYPES.find((option) => option.value === type)
                    if (selected) updateDeliverable(index, { content_type: selected.value })
                  }} />
              </label>
              <label className="field">Required
                <span className="row">
                  <input type="checkbox" checked={item.is_required}
                    onChange={(e) => updateDeliverable(index, { is_required: e.target.checked })} />
                  <span>{item.is_required ? 'Required before completion' : 'Optional'}</span>
                </span>
              </label>
            </div>
            <div className="row">
              <button type="button" className="btn" aria-label="Move deliverable up"
                disabled={index === 0} onClick={() => moveDeliverable(index, -1)}>Move up</button>
              <button type="button" className="btn" aria-label="Move deliverable down"
                disabled={index === value.deliverables.length - 1} onClick={() => moveDeliverable(index, 1)}>Move down</button>
              <button type="button" className="btn btn--danger"
                onClick={() => onChange('deliverables', value.deliverables.filter((_, i) => i !== index))}>Remove</button>
            </div>
          </div>
        ))}
        <div className="row">
          <button type="button" className="btn" onClick={() => onChange('deliverables', [
            ...value.deliverables,
            { title: '', description: '', content_type: 'text', is_required: true },
          ])}>+ Add deliverable</button>
          {onSaveDeliverables && (
            <button type="button" className="btn btn--primary" disabled={savingDeliverables}
              onClick={onSaveDeliverables}>{savingDeliverables ? 'Saving…' : 'Save deliverables'}</button>
          )}
        </div>
      </section>
      <label className="field">Project
        <Select ariaLabel="Project" value={value.project_id}
          options={[{ value: '', label: 'No project' }, ...projects.map((p) => ({ value: p.id, label: p.name }))]}
          onChange={(v) => onChange('project_id', v)} />
      </label>
    </details>
  )
}
