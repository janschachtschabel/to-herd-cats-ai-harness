import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'

/** The backend's source, read as text: every `calendar.*`, `calendar_sync.*`,
 *  `event.*` and `event_proposal.*` (task 19) code an answer (or a linked account's `last_code`, task 13c) can carry is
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
  'calendar.account_paused',
  'calendar.account_resumed',
  'calendar.account_identity_relearned',
  'calendar.copy_target_set',
  // Counted by a sync round (`herd_calendar_sync_events`), never an answer or a
  // `last_code` (Google, task 14 review R14-13).
  'calendar_sync.exceptions_cut',
  'calendar_sync.lone_instance',
  'calendar_sync.instance_missing',
  'calendar_sync.calendar_list_cut',
  // A copy's UID held by another CalDAV member: the copy is refused, counted (task 16).
  'calendar_sync.copy_uid_taken',
  // A copy's id held by an object not ours; a CalDAV text a push cannot write into:
  // the event is refused for the round, counted (review M10b-B-1, B-2).
  'calendar_sync.copy_id_taken',
  'calendar_sync.resource_unmergeable',
  // Live event names and outbox types (`calendars/live.py`).
  'calendar.changed',
  'calendar.emptied',
  'calendar.created', // a calendar itself made, changed, archived (review M10c-C-4)
  'calendar.updated',
  'calendar.archived',
  'event.invited',
  // Outbox type waking accounts with copies to delete (`sync/withdrawal.py`, task 16).
  'calendar_sync.copies_withdrawn',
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
  'calendar.metrics_failed',
  'calendar.sync_round_failed',
  'calendar.fetch_round_failed',
  // The file name of an event's download (`ical_router.py`).
  'event.ics',
])

function backendCodes(): string[] {
  const found = new Set<string>()
  for (const text of Object.values(SOURCES))
    for (const match of text.matchAll(
      /["']((?:calendar|calendar_sync|event|event_proposal)\.[a-z_]+)["']/g,
    ))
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

  /** Codes of the connectors a calendar route answers too (`POST
   *  /api/calendar/accounts`, `…/authorize`; review M10 task 13c, R13c-6). */
  const CONNECTOR_CODES = [
    'connector.origin_invalid',
    'connector.oauth_client_invalid',
    'connector.not_oauth',
  ]

  test.each(['de', 'en'])('the connector codes of linked accounts are worded in %s', (lng) => {
    const missing = CONNECTOR_CODES.filter((code) => !i18n.exists(`errors.${code}`, { lng }))
    expect(missing).toEqual([])
  })

  test.each(['de', 'en'])('every code the calendar can answer is worded in %s', (lng) => {
    const missing = backendCodes().filter((code) => !i18n.exists(`errors.${code}`, { lng }))
    expect(missing).toEqual([])
  })
})
