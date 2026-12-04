import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'
import { makeOccurrence } from '@/test/calendars'
import { startTime, timeRange } from './display'
import { segmentOn } from './layout'

// Module review M10a, finding M10a-C-5: the day the clocks go back (25 October 2026 in
// Berlin, 25 hours). An event from 02:30 summer time to 02:30 winter time lasts an
// hour, but both ends read „02:30“ on the wall clock: a time that repeats is told by
// its zone's short name, the box has its real height, the form judges instants.
const ZONE = 'Europe/Berlin'
const hour = makeOccurrence({
  title: 'Nachtschicht',
  start: '2026-10-25T00:30:00Z', // 02:30 CEST
  end: '2026-10-25T01:30:00Z', // 02:30 CET
})

describe('M10a-C-5: an event inside the doubled hour', () => {
  test('its times tell a start and an end, not one time', () => {
    const text = timeRange(i18n.t.bind(i18n), hour, ZONE, 'de')
    // „02:30“ alone reads as a moment; the two ends must be told apart.
    expect(text).not.toBe('02:30')
    expect(text).toMatch(/02:30.*02:30/)
  })

  test('each end names its zone time, summer then winter', () => {
    const text = timeRange(i18n.t.bind(i18n), hour, ZONE, 'de')
    expect(text).toMatch(/02:30 MESZ.*02:30 MEZ/)
  })

  test('a start in the doubled hour is named alone too', () => {
    expect(startTime(hour, ZONE, 'de')).toBe('02:30 MESZ')
  })

  test('a time the clock shows once stays plain', () => {
    const plain = makeOccurrence({ start: '2026-10-25T09:00:00Z', end: '2026-10-25T10:00:00Z' })
    expect(timeRange(i18n.t.bind(i18n), plain, ZONE, 'de')).toBe('10:00–11:00 Uhr')
    expect(startTime(plain, ZONE, 'de')).toBe('10:00')
  })

  test('two hours across the doubled hour are drawn as two', () => {
    const two = makeOccurrence({ start: '2026-10-25T00:00:00Z', end: '2026-10-25T02:00:00Z' })
    const span = segmentOn(two, '2026-10-25', ZONE)!
    expect(span.end - span.start).toBe(120)
  })

  test('the spring day keeps its boxes on the clock', () => {
    // 28 March 2027: 01:30 to 03:30 CEST is one hour, drawn across the missing hour.
    const spring = makeOccurrence({ start: '2027-03-28T00:30:00Z', end: '2027-03-28T01:30:00Z' })
    expect(segmentOn(spring, '2027-03-28', ZONE)).toEqual({ start: 90, end: 210 })
  })

  test('its box in the time grid has the height of an hour', () => {
    const span = segmentOn(hour, '2026-10-25', ZONE)!
    expect(span.end - span.start).toBe(60)
  })
})

describe('M10a-C-5: editing an event inside the doubled hour', () => {
  test('the form does not call its own times a problem', async () => {
    const { makeEvent } = await import('@/test/calendars')
    const { problemsOf, valuesOf } = await import('./event/form')
    const stored = makeEvent({ starts_at: hour.start, ends_at: hour.end, time_zone: ZONE })
    // Opened as stored, nothing typed: saving (a new title, say) must not be refused
    // as „Ende vor Beginn“.
    expect(problemsOf(valuesOf(stored, null, stored, ZONE))).toEqual({})
  })

  test('the form refuses an end before the start by instants', async () => {
    const { makeEvent } = await import('@/test/calendars')
    const { problemsOf, valuesOf } = await import('./event/form')
    const stored = makeEvent({ starts_at: hour.start, ends_at: hour.end, time_zone: ZONE })
    const values = valuesOf(stored, null, stored, ZONE)
    // The end typed as 02:00 (the first one): before the start, 02:30 summer time.
    expect(problemsOf({ ...values, endTime: '02:00' })).toEqual({ endDate: 'endBeforeStart' })
  })

  test('a saved change keeps an untouched start in the second 02:30', async () => {
    const { makeEvent } = await import('@/test/calendars')
    const { boundsAt, startWall, valuesOf } = await import('./event/form')
    // 02:30 winter time (01:30 UTC) to 04:00; the end is moved to 04:30.
    const late = makeEvent({
      starts_at: '2026-10-25T01:30:00Z',
      ends_at: '2026-10-25T03:00:00Z',
      time_zone: ZONE,
    })
    const values = { ...valuesOf(late, null, late, ZONE), endTime: '04:30' }
    expect(boundsAt(values, startWall(values))).toEqual({
      starts_at: '2026-10-25T01:30:00.000Z',
      ends_at: '2026-10-25T03:30:00.000Z',
    })
  })
})
