const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
const FULL = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

export const DAY_LABELS = DAYS

function parse(iso: string): Date { return new Date(`${iso}T00:00:00`) }

export function shortDate(iso: string): string {
  const d = parse(iso)
  return `${DAYS[(d.getDay() + 6) % 7]} ${d.getDate()} ${d.toLocaleString('en-GB', { month: 'short' })}`
}

export function longDate(iso: string): string {
  const d = parse(iso)
  return `${FULL[(d.getDay() + 6) % 7]}, ${d.getDate()} ${d.toLocaleString('en-GB', { month: 'long' })}`
}

export function dayTitle(iso: string, today: string): string {
  return iso === today ? `Today, ${shortDate(iso)}` : shortDate(iso)
}

/** A timestamp as the team sees it: time of day today, date and time otherwise. */
export function stampOf(stamp: string, today: string, tz: string): string {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
  }).formatToParts(new Date(stamp))
  const get = (t: string) => parts.find((p) => p.type === t)?.value ?? ''
  const iso = `${get('year')}-${get('month')}-${get('day')}`
  const time = `${get('hour')}:${get('minute')}`
  return iso === today ? time : `${shortDate(iso)} ${time}`
}

export function daysText(days: number[]): string {
  const s = [...days].sort((a, b) => a - b)
  if (s.length === 7) return 'Every day'
  if (s.join() === '0,1,2,3,4') return 'Weekdays'
  if (s.length === 1) return `Every ${FULL[s[0]]}`
  return s.map((d) => DAYS[d]).join(', ')
}

export function scheduleText(t: { recurrence_type: string; start_date: string; end_date: string | null; weekdays: number[] }): string {
  if (t.recurrence_type === 'one_time') return `One time · ${shortDate(t.start_date)}`
  const base = daysText(t.weekdays)
  return t.end_date ? `${base} until ${shortDate(t.end_date)}` : base
}

export function initials(name: string): string {
  return name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join('')
}

export function fileSize(n: number): string {
  if (n < 1024) return `${n} B`
  if (n < 1024 * 1024) return `${Math.round(n / 1024)} KB`
  return `${(n / (1024 * 1024)).toFixed(1)} MB`
}

export function plural(n: number, one: string, many = `${one}s`): string {
  return `${n} ${n === 1 ? one : many}`
}
