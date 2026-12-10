import { describe, expect, it } from 'vitest'
import { PRIORITY_LABEL, PRIORITY_OPTIONS, RECURRENCE_LABEL, RECURRENCE_OPTIONS, STATUS_LABEL } from './labels'
import { PRIORITIES, RECURRENCES, STATUSES } from '../vocab.generated'

describe('every backend word has a label', () => {
  it('statuses', () => expect(Object.keys(STATUS_LABEL).sort()).toEqual([...STATUSES].sort()))
  it('priorities', () => expect(Object.keys(PRIORITY_LABEL).sort()).toEqual([...PRIORITIES].sort()))
  it('repeat types', () => expect(Object.keys(RECURRENCE_LABEL).sort()).toEqual([...RECURRENCES].sort()))
  it('form options follow the backend order', () => {
    expect(PRIORITY_OPTIONS.map(([v]) => v)).toEqual([...PRIORITIES])
    expect(RECURRENCE_OPTIONS.map(([v]) => v)).toEqual([...RECURRENCES])
  })
})
