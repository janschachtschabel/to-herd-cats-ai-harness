import { describe, expect, test } from 'vitest'
import { makeEvent, makeOccurrence } from '@/test/calendars'
import { currentOf, inWindow } from './live'

const opened = makeOccurrence({
  event_id: 'weekly',
  recurring: true,
  recurrence_id: '2026-11-19T10:00:00',
})
const settled = { answered: true, complete: true }

describe('the opened occurrence as the window holds it now', () => {
  test('found by its recurrence id, also once it became an override', () => {
    const moved = { ...opened, start: '2026-11-19T13:00:00Z' }
    expect(inWindow(opened, [moved], settled)).toBe(moved)
    const override = { ...moved, event_id: 'override', series_id: 'weekly' }
    expect(inWindow(opened, [override], settled)).toBe(override)
  })

  test('gone only once the window answered for its time', () => {
    expect(inWindow(opened, [], settled)).toBe('gone')
    expect(inWindow(opened, [], { answered: false, complete: true })).toBeNull()
    // An agenda whose loaded pages end before it cannot tell.
    const earlier = makeOccurrence({ start: '2026-11-18T09:00:00Z' })
    expect(inWindow(opened, [earlier], { answered: true, complete: false })).toBeNull()
  })

  test('a single event takes its times from the stored row, not the window', () => {
    const single = makeOccurrence({ event_id: 'one' })
    const stored = makeEvent({
      id: 'one',
      starts_at: '2026-11-19T13:00:00Z',
      ends_at: '2026-11-19T14:00:00Z',
    })
    expect(currentOf(single, stored, 'gone')).toMatchObject({
      start: '2026-11-19T13:00:00Z',
      end: '2026-11-19T14:00:00Z',
    })
  })
})
