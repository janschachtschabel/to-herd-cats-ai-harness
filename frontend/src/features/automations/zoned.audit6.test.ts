import { expect, test } from 'vitest'
import { isoToZoned, zonedToIso } from './zoned'

// Audit 6, AU6-3: a wall time the clocks skip moves on by the gap, as the server's
// `calendars/zones.localise` does; west of UTC it moves back instead.
test.each([
  ['Europe/Berlin', '2026-03-29', '02:30', '03:30'],
  ['America/New_York', '2026-03-08', '02:30', '03:30'],
  ['America/St_Johns', '2026-03-08', '02:30', '03:30'],
])('AU6-3 a skipped wall time in %s moves on, never back', (zone, date, time, moved) => {
  expect(isoToZoned(zonedToIso(date, time, zone)!, zone)).toEqual({ date, time: moved })
})
