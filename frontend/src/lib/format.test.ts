import { describe, expect, it } from 'vitest'
import { daysText, fileSize, initials, plural, scheduleText, shortDate, stampOf } from './format'

describe('dates', () => {
  it('shows a short date with the weekday', () => {
    expect(shortDate('2026-12-10')).toBe('Thu 10 Dec')
    expect(shortDate('2026-12-07')).toBe('Mon 7 Dec')
    expect(shortDate('2026-12-13')).toBe('Sun 13 Dec')
  })
})

describe('stampOf (times are shown in the team timezone)', () => {
  it('shows only the time when it is today in the team timezone', () => {
    expect(stampOf('2026-12-10T09:05:00Z', '2026-12-10', 'Africa/Lagos')).toBe('10:05')
  })
  it('moves to the next day when the team is ahead of UTC', () => {
    // 23:30 UTC is already 00:30 on the 11th in Lagos (UTC+1)
    expect(stampOf('2026-12-10T23:30:00Z', '2026-12-10', 'Africa/Lagos')).toBe('Fri 11 Dec 00:30')
    expect(stampOf('2026-12-10T23:30:00Z', '2026-12-11', 'Africa/Lagos')).toBe('00:30')
  })
  it('stays on the same day when the team is behind UTC', () => {
    expect(stampOf('2026-12-11T02:00:00Z', '2026-12-10', 'America/New_York')).toBe('21:00')
  })
})

describe('schedule text', () => {
  it('names common day sets in words', () => {
    expect(daysText([0, 1, 2, 3, 4, 5, 6])).toBe('Every day')
    expect(daysText([4, 3, 2, 1, 0])).toBe('Weekdays')
    expect(daysText([2])).toBe('Every Wednesday')
    expect(daysText([5, 0])).toBe('Mon, Sat')
  })
  it('describes one-time, ongoing and period tasks', () => {
    const base = { start_date: '2026-12-10', end_date: null, weekdays: [0, 1, 2, 3, 4] }
    expect(scheduleText({ ...base, recurrence_type: 'one_time', weekdays: [] })).toBe('One time · Thu 10 Dec')
    expect(scheduleText({ ...base, recurrence_type: 'permanent' })).toBe('Weekdays')
    expect(scheduleText({ ...base, recurrence_type: 'period', end_date: '2026-12-24' })).toBe('Weekdays until Thu 24 Dec')
  })
})

describe('small helpers', () => {
  it('makes initials from at most two words', () => {
    expect(initials('ada lovelace')).toBe('AL')
    expect(initials('  Tunde  ')).toBe('T')
    expect(initials('Mary Jane Watson')).toBe('MJ')
  })
  it('formats file sizes', () => {
    expect(fileSize(900)).toBe('900 B')
    expect(fileSize(2048)).toBe('2 KB')
    expect(fileSize(5 * 1024 * 1024)).toBe('5.0 MB')
  })
  it('pluralises', () => {
    expect(plural(1, 'file')).toBe('1 file')
    expect(plural(0, 'file')).toBe('0 files')
    expect(plural(2, 'person', 'people')).toBe('2 people')
  })
})
