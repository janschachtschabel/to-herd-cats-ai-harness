import { describe, expect, test } from 'vitest'
import { calendarSearch } from './search'

describe('calendar address', () => {
  test('takes a space id, a view and a real day; refuses the rest', () => {
    const space = '0190A2B3-C4D5-7E6F-8A9B-0C1D2E3F4A5B'
    expect(calendarSearch({ space, view: 'week', date: '2026-11-19' })).toEqual({
      space: space.toLowerCase(),
      view: 'week',
      date: '2026-11-19',
    })
    expect(calendarSearch({ space: 'x', view: 'year', date: '2026-02-30' })).toEqual({
      space: undefined,
      view: undefined,
      date: undefined,
    })
    expect(calendarSearch({ date: '2400-01-01' }).date).toBeUndefined()
  })

  test('takes an event id, an occurrence’s start and a subscription calendar (M10a-C-8)', () => {
    const event = '0190A2B3-C4D5-7E6F-8A9B-0C1D2E3F4A5D'
    const calendar = '0190a2b3-c4d5-7e6f-8a9b-0c1d2e3f4a5e'
    expect(
      calendarSearch({ event, occurrence: '2026-11-23T23:30:00Z', subscription: calendar }),
    ).toEqual({
      event: event.toLowerCase(),
      occurrence: '2026-11-23T23:30:00Z',
      subscription: calendar,
    })
    expect(calendarSearch({ event: 'x', occurrence: 'soon', subscription: 7 })).toEqual({})
    // An occurrence without its event means nothing.
    expect(calendarSearch({ occurrence: '2026-11-23T23:30:00Z' }).occurrence).toBeUndefined()
  })
})
