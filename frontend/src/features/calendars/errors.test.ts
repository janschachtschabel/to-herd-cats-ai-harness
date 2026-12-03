import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'

/** The backend's source, read as text: every `calendar.*`, `calendar_sync.*` and
 *  `event.*` code an answer (or a linked account's `last_code`, task 13c) can carry is
 *  a string literal there (`ValidationFailed`/`Conflict`/`NotFound`/
 *  `Forbidden`/`RateLimited` codes, `SeriesInvalid`/`RuleInvalid` ones that become
 *  422s). A code added there without a text fails this test (review M10 task 12a,
 *  R12a-10). */
const SOURCES = import.meta.glob<string>('../../../../backend/app/**/*.py', {
  query: '?raw',
  import: 'default',
  eager: true,
})

/** Literals of the same shape that are no answers, each with what it is. A new one
 *  that is no answer either belongs here. */
const NOT_ANSWERS = new Set([
  // Rights (`core/permissions.py`).
  'calendar.read',
  'calendar.write',
  'calendar.moderate',
  'calendar.manage',
  'calendar.sync',
  'calendar.feed',
  // Audit actions.
  'calendar.private_read',
  'calendar.admin_write',
  'calendar.settings_set',
  'calendar.imported',
  'calendar.subscribed',
  'calendar.subscription_changed',
  'calendar.unsubscribed',
  'calendar.account_connected',
  'calendar.account_disconnected',
  'calendar.linked',
  'calendar.link_changed',
  'calendar.unlinked',
  'calendar.sync_paused',
  'calendar.sync_resumed',
  // Live event names.
  'calendar.changed',
  'event.invited',
  // Columns of a composite foreign key (`event_models.py`).
  'calendar.id',
  'calendar.space_id',
  // Log messages.
  'calendar.series_unreadable',
  'calendar.reminder_too_dense',
  'calendar.reminder_failed',
  'calendar.parse_failed',
  'calendar.fetch_failed',
  'calendar.fetch_pass_failed',
  'calendar.sync_failed',
  'calendar.sync_pass_failed',
  // The file name of an event's download (`ical_router.py`).
  'event.ics',
])

function backendCodes(): string[] {
  const found = new Set<string>()
  for (const text of Object.values(SOURCES))
    for (const match of text.matchAll(/["']((?:calendar|calendar_sync|event)\.[a-z_]+)["']/g))
      found.add(match[1]!)
  return [...found].filter((code) => !NOT_ANSWERS.has(code)).sort()
}

describe('calendar error texts', () => {
  test('the backend is read, and its codes are found', () => {
    expect(Object.keys(SOURCES).length).toBeGreaterThan(100)
    expect(backendCodes()).toEqual(
      expect.arrayContaining([
        'calendar.freebusy_limited',
        'calendar_sync.account_not_found',
        'event.version_conflict',
      ]),
    )
  })

  test.each(['de', 'en'])('every code the calendar can answer is worded in %s', (lng) => {
    const missing = backendCodes().filter((code) => !i18n.exists(`errors.${code}`, { lng }))
    expect(missing).toEqual([])
  })
})
