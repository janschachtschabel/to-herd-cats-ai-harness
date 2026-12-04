import { describe, expect, test } from 'vitest'
import { makeEvent } from '@/test/calendars'
import { changeOf, targetOf } from './change'
import { edit, series, third, ZONE } from './fixtures.test-helper'
import { valuesOf } from './form'

// Re-check of the fix wave of M10 task 11 (53c2cfd): `ruleOf` sends a rule only when
// the person set one, but the server moves a rule only while the series keeps its
// kind (timed or all-day).
describe('RC11-2: a series with an end day turned all-day', () => {
  test('sends its rule with the end as a date (the server refuses the instant)', () => {
    const ending = makeEvent({ ...series, rrule: 'FREQ=WEEKLY;UNTIL=20261217T225959Z;BYDAY=TH' })
    const initial = valuesOf(ending, third, ending, ZONE)
    const target = targetOf('all', {
      event: ending,
      series: null,
      occurrence: '2026-11-19T10:00:00',
    })
    const body = changeOf(initial, edit(initial, { allDay: true }), target)
    expect(body).toMatchObject({ all_day: true, rrule: 'FREQ=WEEKLY;UNTIL=20261217;BYDAY=TH' })
  })
})

describe('RC11-2: an all-day series with an end day given a time', () => {
  test('sends its rule with the end at that day’s midnight in the zone', () => {
    const allDay = makeEvent({
      ...series,
      all_day: true,
      starts_at: '2026-11-05T00:00:00Z',
      ends_at: '2026-11-06T00:00:00Z',
      first_day: '2026-11-05',
      last_day: '2026-11-05',
      time_zone: null,
      busy: false,
      rrule: 'FREQ=WEEKLY;UNTIL=20261217;BYDAY=TH',
    })
    const occurrence = { start: '2026-11-19T00:00:00Z', end: '2026-11-20T00:00:00Z' }
    const initial = valuesOf(allDay, occurrence, allDay, ZONE)
    const target = targetOf('all', {
      event: allDay,
      series: null,
      occurrence: '2026-11-19T00:00:00',
    })
    const timed = edit(initial, { allDay: false, startTime: '10:00', endTime: '11:00' })
    const body = changeOf(initial, timed, target)
    // 17 December 23:59:59 in Berlin (UTC+1) is 22:59:59 UTC.
    expect(body).toMatchObject({
      all_day: false,
      rrule: 'FREQ=WEEKLY;UNTIL=20261217T225959Z;BYDAY=TH',
    })
  })

  test('a single event turned all-day sends no rule', () => {
    const single = makeEvent({ ...series, rrule: null })
    const initial = valuesOf(single, third, single, ZONE)
    const target = targetOf('all', { event: single, series: null, occurrence: null })
    expect(changeOf(initial, edit(initial, { allDay: true }), target)).not.toHaveProperty('rrule')
  })
})
