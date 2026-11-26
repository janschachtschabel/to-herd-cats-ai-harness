import { describe, expect, test } from 'vitest'
import { newValues } from '../event/form'
import { barsOn, defaultDuration, overlapsAny, pickInterval, searchProblem } from './timeline'

const day = { from: '2026-11-19T00:00:00Z', to: '2026-11-20T00:00:00Z' }

describe('busy bars on a day', () => {
  test('spans become shares of the day, cut at its bounds; outside ones are left out', () => {
    expect(
      barsOn(
        [
          { start: '2026-11-18T22:00:00Z', end: '2026-11-19T06:00:00Z' },
          { start: '2026-11-19T12:00:00Z', end: '2026-11-19T18:00:00Z' },
          { start: '2026-11-20T01:00:00Z', end: '2026-11-20T02:00:00Z' },
        ],
        day.from,
        day.to,
      ),
    ).toEqual([
      { left: 0, width: 25 },
      { left: 50, width: 25 },
    ])
  })

  test('a span touching the event only at its end is no overlap', () => {
    const event = { start: '2026-11-19T10:00:00Z', end: '2026-11-19T11:00:00Z' }
    expect(
      overlapsAny([{ start: '2026-11-19T09:00:00Z', end: '2026-11-19T10:00:00Z' }], event),
    ).toBe(false)
    expect(
      overlapsAny([{ start: '2026-11-19T10:55:00Z', end: '2026-11-19T12:00:00Z' }], event),
    ).toBe(true)
  })
})

describe('picking a slot', () => {
  const values = newValues({ calendarId: 'c', day: '2026-11-19', zone: 'Europe/Berlin' })

  test('the form takes the slot’s times in its zone, also its length', () => {
    const picked = pickInterval(
      values,
      { start: '2026-11-23T13:30:00Z', end: '2026-11-23T14:15:00Z' },
      { follow: true },
    )
    expect(picked).toMatchObject({
      allDay: false,
      startDate: '2026-11-23',
      startTime: '14:30',
      endDate: '2026-11-23',
      endTime: '15:15',
    })
  })

  test('an all-day event picked becomes one with times', () => {
    const picked = pickInterval(
      { ...values, allDay: true, busy: false },
      { start: '2026-11-19T08:00:00Z', end: '2026-11-19T09:00:00Z' },
      { follow: true },
    )
    expect(picked).toMatchObject({
      allDay: false,
      busy: true,
      startTime: '09:00',
      endTime: '10:00',
    })
  })

  test('a weekly rule on the start’s weekday follows it when the form lets it', () => {
    const weekly = {
      ...values,
      recurrence: { ...values.recurrence, kind: 'weekly' as const, weekdays: ['TH' as const] },
    }
    const slot = { start: '2026-11-24T08:00:00Z', end: '2026-11-24T09:00:00Z' }
    expect(pickInterval(weekly, slot, { follow: true }).recurrence).toMatchObject({
      weekdays: ['TU'],
    })
    expect(pickInterval(weekly, slot, { follow: false }).recurrence).toMatchObject({
      weekdays: ['TH'],
    })
  })
})

describe('the search', () => {
  test('the duration defaults to the event’s length when it fits the grid', () => {
    const values = newValues({ calendarId: 'c', day: '2026-11-19', zone: 'UTC' })
    expect(defaultDuration(values)).toBe(60)
    expect(defaultDuration({ ...values, endTime: '09:45' })).toBe(45)
    expect(defaultDuration({ ...values, endTime: '09:07' })).toBe(60)
    expect(defaultDuration({ ...values, allDay: true })).toBe(60)
  })

  test.each([
    [
      {
        duration: 45,
        first: '2026-11-19',
        last: '2026-11-30',
        from: '09:00',
        to: '17:00',
        zone: 'UTC',
      },
      null,
    ],
    [
      {
        duration: 47,
        first: '2026-11-19',
        last: '2026-11-30',
        from: '09:00',
        to: '17:00',
        zone: 'UTC',
      },
      'calendar.invalid_duration',
    ],
    [
      {
        duration: 0,
        first: '2026-11-19',
        last: '2026-11-30',
        from: '09:00',
        to: '17:00',
        zone: 'UTC',
      },
      'calendar.invalid_duration',
    ],
    [
      {
        duration: 1445,
        first: '2026-11-19',
        last: '2026-11-30',
        from: '09:00',
        to: '17:00',
        zone: 'UTC',
      },
      'calendar.invalid_duration',
    ],
    [
      {
        duration: 30,
        first: '2026-11-30',
        last: '2026-11-19',
        from: '09:00',
        to: '17:00',
        zone: 'UTC',
      },
      'calendar.invalid_window',
    ],
    [
      {
        duration: 30,
        first: '2026-11-01',
        last: '2027-01-02',
        from: '09:00',
        to: '17:00',
        zone: 'UTC',
      },
      'calendar.window_too_long',
    ],
    [
      {
        duration: 30,
        first: '2026-11-19',
        last: '2026-11-30',
        from: '17:00',
        to: '09:00',
        zone: 'UTC',
      },
      'calendar.invalid_working_hours',
    ],
    [
      { duration: 30, first: '', last: '2026-11-30', from: '09:00', to: '17:00', zone: 'UTC' },
      'calendar.invalid_window',
    ],
  ])('%o → %s', (search, problem) => expect(searchProblem(search)).toBe(problem))
})
