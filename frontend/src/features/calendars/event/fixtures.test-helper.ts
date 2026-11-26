import { makeEvent } from '@/test/calendars'
import type { EventValues } from './form'

// Shared by the event dialog's pure tests (`change*.test.ts`, `form.test.ts`).
export const ZONE = 'Europe/Berlin'
// A weekly series from Thursday 5 November 2026, 10:00–11:00 in Berlin (09:00 UTC).
export const series = makeEvent({
  id: 'series',
  rrule: 'FREQ=WEEKLY;BYDAY=TH',
  starts_at: '2026-11-05T09:00:00Z',
  ends_at: '2026-11-05T10:00:00Z',
  time_zone: ZONE,
  version: 4,
})
// Its occurrence of 19 November, as the window names it.
export const third = { start: '2026-11-19T09:00:00Z', end: '2026-11-19T10:00:00Z' }

export const edit = (values: EventValues, patch: Partial<EventValues>): EventValues => ({
  ...values,
  ...patch,
})
