import { describe, expect, test } from 'vitest'
import { makeEvent } from '@/test/calendars'
import { edit, series, third, ZONE } from './fixtures.test-helper'
import { createBody, moveStart, newValues, problemsOf, toggleAllDay, valuesOf } from './form'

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

  test('the n-th weekday becomes „the last“ on a fifth weekday (RC11-1)', () => {
    const nth = {
      ...base,
      recurrence: { ...base.recurrence, kind: 'monthly' as const, monthly: 'weekday' as const },
    }
    // Thursday 29 October 2026 is the 5th Thursday: offered as „the last“ only.
    expect(moveStart(nth, { startDate: '2026-10-29' }).recurrence.monthly).toBe('last')
  })
})

describe('a new event’s body', () => {
  test('one with a time: instants and its zone, the rule when it repeats', () => {
    const values = edit(newValues({ calendarId: 'cal', day: '2026-11-19', zone: ZONE }), {
      title: 'Planung',
      startTime: '10:00',
      endTime: '11:30',
    })
    values.recurrence = { ...values.recurrence, kind: 'weekly', weekdays: ['TH'] }
    expect(createBody(values)).toEqual({
      title: 'Planung',
      description: '',
      location: '',
      all_day: false,
      starts_at: '2026-11-19T09:00:00.000Z',
      ends_at: '2026-11-19T10:30:00.000Z',
      time_zone: ZONE,
      rrule: 'FREQ=WEEKLY;BYDAY=TH',
      status: 'confirmed',
      visibility: 'default',
      busy: true,
    })
  })

  test('an all-day one: its days, no zone, free by default', () => {
    const values = edit(newValues({ calendarId: 'cal', day: '2026-11-19', zone: ZONE }), {
      title: 'Klausur',
      allDay: true,
      busy: false,
      endDate: '2026-11-20',
      private: true,
    })
    expect(createBody(values)).toEqual({
      title: 'Klausur',
      description: '',
      location: '',
      all_day: true,
      first_day: '2026-11-19',
      last_day: '2026-11-20',
      rrule: null,
      status: 'confirmed',
      visibility: 'private',
      busy: false,
    })
  })
})

describe('the form of a stored event', () => {
  test('shows the opened occurrence’s wall times in the event’s zone and the series’ rule', () => {
    const values = valuesOf(series, third, series, 'America/New_York')
    expect(values).toMatchObject({
      startDate: '2026-11-19',
      startTime: '10:00',
      endDate: '2026-11-19',
      endTime: '11:00',
      zone: ZONE,
    })
    expect(values.recurrence).toMatchObject({ kind: 'weekly', weekdays: ['TH'] })
  })

  test('an all-day occurrence shows its first and last day', () => {
    const allDay = makeEvent({
      all_day: true,
      time_zone: null,
      starts_at: '2026-11-19T00:00:00Z',
      ends_at: '2026-11-21T00:00:00Z',
      first_day: '2026-11-19',
      last_day: '2026-11-20',
    })
    const values = valuesOf(allDay, null, allDay, ZONE)
    expect(values).toMatchObject({ allDay: true, startDate: '2026-11-19', endDate: '2026-11-20' })
  })
})
