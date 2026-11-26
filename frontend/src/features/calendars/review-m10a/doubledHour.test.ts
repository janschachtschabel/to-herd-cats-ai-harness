import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'
import { makeOccurrence } from '@/test/calendars'
import { timeRange } from '../display'
import { segmentOn } from '../layout'

// Module review M10a, finding M10a-C-5: the day the clocks go back (25 October 2026 in
// Berlin, 25 hours). An event from 02:30 summer time to 02:30 winter time lasts an
// hour, but both ends read „02:30“ on the wall clock.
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

  test('its box in the time grid has the height of an hour', () => {
    const span = segmentOn(hour, '2026-10-25', ZONE)!
    expect(span.end - span.start).toBe(60)
  })
})

describe('M10a-C-5: editing an event inside the doubled hour', () => {
  test('the form does not call its own times a problem', async () => {
    const { makeEvent } = await import('@/test/calendars')
    const { problemsOf, valuesOf } = await import('../event/form')
    const stored = makeEvent({ starts_at: hour.start, ends_at: hour.end, time_zone: ZONE })
    // Opened as stored, nothing typed: saving (a new title, say) must not be refused
    // as „Ende vor Beginn“.
    expect(problemsOf(valuesOf(stored, null, stored, ZONE))).toEqual({})
  })
})
