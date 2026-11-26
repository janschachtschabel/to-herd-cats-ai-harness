import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'

/** Every `calendar.*` and `event.*` code an answer to the calendar's interface can
 *  carry (`backend/app/modules/calendars`, `ValidationFailed`/`Conflict`/`NotFound`/
 *  `Forbidden`/`RateLimited`); audit actions, rights and log names are no answers. */
const CODES = [
  'calendar.cursor_time_zone',
  'calendar.default_kept',
  'calendar.freebusy_limited',
  'calendar.invalid_duration',
  'calendar.invalid_time_zone',
  'calendar.invalid_window',
  'calendar.invalid_working_hours',
  'calendar.limit',
  'calendar.no_people',
  'calendar.not_found',
  'calendar.overlay_kind_unknown',
  'calendar.settings_version_conflict',
  'calendar.too_many_people',
  'calendar.version_conflict',
  'calendar.window_out_of_range',
  'calendar.window_too_dense',
  'calendar.window_too_long',
  'event.attendee_duplicate',
  'event.attendee_unknown',
  'event.invalid_time',
  'event.invalid_time_zone',
  'event.not_found',
  'event.not_invited',
  'event.occurrence_overridden',
  'event.occurrence_required',
  'event.occurrence_unknown',
  'event.private',
  'event.reminders_invalid',
  'event.reminders_people_only',
  'event.rrule_invalid',
  'event.rrule_unsupported',
  'event.scope_invalid',
  'event.series_overlaps',
  'event.time_out_of_range',
  'event.too_long',
  'event.too_many_attendees',
  'event.too_many_dates',
  'event.uid_taken',
  'event.version_conflict',
  'event.visibility_organiser_only',
]

describe('calendar error texts', () => {
  test.each(['de', 'en'])('every code the calendar can answer is worded in %s', (lng) => {
    const missing = CODES.filter((code) => !i18n.exists(`errors.${code}`, { lng }))
    expect(missing).toEqual([])
  })
})
