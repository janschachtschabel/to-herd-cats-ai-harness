import { describe, expect, test } from 'vitest'
import { makeEvent } from '@/test/calendars'
import { changeOf, targetOf } from './change'
import { edit, series, third, ZONE } from './fixtures'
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
