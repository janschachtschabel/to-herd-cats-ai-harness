import { describe, expect, test } from 'vitest'
import { makeEvent } from '@/test/calendars'
import { parseRecurrence } from '../recurrence/rrule'
import { changeOf, targetOf } from './change'
import { valuesOf } from './form'

// Review of M10 task 11: what the series editor reads from rules the server itself
// writes when it splits a series (`series_cut.until_before`, `explicit_rule`).
const ZONE = 'Europe/Berlin'

describe('review task 11: rules the server writes on a split', () => {
  // „Dieser und folgende“ at 19 November left this old part: Thursdays 10:00 in
  // Berlin, ending one second before 19 November 10:00 (08:59:59 UTC). Its last
  // occurrence is 12 November.
  const old = makeEvent({
    id: 'old',
    rrule: 'FREQ=WEEKLY;UNTIL=20261119T085959Z;BYDAY=TH',
    starts_at: '2026-11-05T09:00:00Z',
    ends_at: '2026-11-05T10:00:00Z',
    time_zone: ZONE,
    version: 2,
  })
  const second = { start: '2026-11-12T09:00:00Z', end: '2026-11-12T10:00:00Z' }

  test('R11-1: the last day shown is the last day it can happen on', () => {
    const values = valuesOf(old, second, old, ZONE)
    expect(values.recurrence).toMatchObject({ kind: 'weekly', end: 'until' })
    expect(values.recurrence.until).toBe('2026-11-12')
  })

  test('R11-1: another rule for the old part does not bring 19 November back', () => {
    const initial = valuesOf(old, second, old, ZONE)
    const values = {
      ...initial,
      recurrence: { ...initial.recurrence, weekdays: ['TU', 'TH'] as ('TU' | 'TH')[] },
    }
    const target = targetOf('all', {
      event: old,
      series: null,
      occurrence: '2026-11-12T10:00:00',
    })
    const rule = changeOf(initial, values, target)?.rrule ?? ''
    const until = /UNTIL=(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z/.exec(rule)
    expect(until).not.toBeNull()
    const [, y, m, d, h, min, s] = until!
    // 19 November 10:00 in Berlin belongs to the part split off.
    expect(Date.parse(`${y}-${m}-${d}T${h}:${min}:${s}Z`)).toBeLessThan(
      Date.parse('2026-11-19T09:00:00Z'),
    )
  })

  test('R11-2: a yearly part split off (month and day written out) is still „jährlich“', () => {
    const rule = 'FREQ=YEARLY;BYMONTH=11;BYMONTHDAY=23'
    const form = parseRecurrence(rule, [], { day: '2028-11-23', allDay: false, zone: ZONE })
    expect(form.kind).toBe('yearly')
  })

  test('R11-7: another interval keeps the day of the month where the start is off the rule', () => {
    // An imported series: DTSTART 5 November, then every 15th (DTSTART always counts).
    const odd = makeEvent({
      id: 'odd',
      rrule: 'FREQ=MONTHLY;BYMONTHDAY=15',
      starts_at: '2026-11-05T09:00:00Z',
      ends_at: '2026-11-05T10:00:00Z',
      time_zone: ZONE,
    })
    const december = { start: '2026-12-15T09:00:00Z', end: '2026-12-15T10:00:00Z' }
    const initial = valuesOf(odd, december, odd, ZONE)
    expect(initial.recurrence).toMatchObject({ kind: 'monthly', monthly: 'day' })
    const values = { ...initial, recurrence: { ...initial.recurrence, interval: 2 } }
    const target = targetOf('all', { event: odd, series: null, occurrence: '2026-12-15T10:00:00' })
    expect(changeOf(initial, values, target)?.rrule).toBe('FREQ=MONTHLY;INTERVAL=2;BYMONTHDAY=15')
  })
})
