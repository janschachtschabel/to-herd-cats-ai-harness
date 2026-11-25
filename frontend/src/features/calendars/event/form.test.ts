import { describe, expect, test } from 'vitest'
import { moveStart, newValues, problemsOf, toggleAllDay } from './form'

const base = newValues({ calendarId: 'cal', day: '2026-11-19', zone: 'Europe/Berlin' })

describe('the event form’s own rules', () => {
  test('moving the start keeps the length', () => {
    const moved = moveStart(base, { startTime: '14:30' })
    expect(moved).toMatchObject({ startTime: '14:30', endDate: '2026-11-19', endTime: '15:30' })
    const nextDay = moveStart(
      { ...base, endTime: '23:30', startTime: '23:00' },
      { startTime: '23:45' },
    )
    expect(nextDay).toMatchObject({ endDate: '2026-11-20', endTime: '00:15' })
  })

  test('a weekly rule on the start’s weekday follows the start to another day', () => {
    const weekly = { ...base, recurrence: { ...base.recurrence, kind: 'weekly' as const } }
    expect(moveStart(weekly, { startDate: '2026-11-20' }).recurrence.weekdays).toEqual(['FR'])
    const chosen = {
      ...weekly,
      recurrence: { ...weekly.recurrence, weekdays: ['MO' as const, 'TH' as const] },
    }
    expect(moveStart(chosen, { startDate: '2026-11-20' }).recurrence.weekdays).toEqual(['MO', 'TH'])
  })

  test('an unfinished time keeps the end as it is', () => {
    expect(moveStart(base, { startTime: '' })).toMatchObject({ startTime: '', endTime: '10:00' })
  })

  test('all-day is free by default, with a time busy, unless one chose otherwise', () => {
    expect(toggleAllDay(base, true)).toMatchObject({ allDay: true, busy: false })
    expect(toggleAllDay({ ...base, allDay: true, busy: false }, false).busy).toBe(true)
    expect(toggleAllDay({ ...base, busy: false }, true).busy).toBe(false)
  })

  test('problems: an end before the start, a series without days or with a bad end', () => {
    expect(problemsOf({ ...base, endTime: '08:00' })).toEqual({ endDate: 'endBeforeStart' })
    expect(problemsOf({ ...base, startTime: '' })).toEqual({ startDate: 'startMissing' })
    const rule = base.recurrence
    expect(problemsOf({ ...base, recurrence: { ...rule, kind: 'weekly', weekdays: [] } })).toEqual({
      recurrence: 'weekdaysMissing',
    })
    expect(
      problemsOf({ ...base, recurrence: { ...rule, kind: 'daily', end: 'count', count: 0 } }),
    ).toEqual({ recurrence: 'countRange' })
    expect(
      problemsOf({
        ...base,
        recurrence: { ...rule, kind: 'daily', end: 'until', until: '2026-11-01' },
      }),
    ).toEqual({ recurrence: 'untilBeforeStart' })
    expect(problemsOf(base)).toEqual({})
  })

  test('„the last“ weekday of the month becomes the n-th once the start leaves the last week', () => {
    const last = {
      ...base,
      startDate: '2026-11-26',
      endDate: '2026-11-26',
      recurrence: { ...base.recurrence, kind: 'monthly' as const, monthly: 'last' as const },
    }
    expect(moveStart(last, { startDate: '2026-11-19' }).recurrence.monthly).toBe('weekday')
    expect(moveStart(last, { startDate: '2026-11-27' }).recurrence.monthly).toBe('last')
  })
})
