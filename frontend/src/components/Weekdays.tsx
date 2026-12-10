import { DAY_LABELS } from '../lib/format'

export function Weekdays({ value, onChange }: { value: number[]; onChange: (v: number[]) => void }) {
  const flip = (d: number) => onChange(value.includes(d) ? value.filter((x) => x !== d) : [...value, d].sort())
  return (
    <div className="days" role="group" aria-label="Days of the week">
      {DAY_LABELS.map((label, d) => (
        <button key={label} type="button" className="toggle toggle--dark" aria-pressed={value.includes(d)} onClick={() => flip(d)}>
          {label}
        </button>
      ))}
    </div>
  )
}
