import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'
import { codeText } from '@/lib/errors'

/** The backend's source, read as text: every `drive.*`, `google.*` and
 *  `integrations.*` code an answer or a Drive connection's `last_code` can carry is a
 *  string literal there. A code added there without a text fails this test (M11 task 7,
 *  as the calendar's `errors.test.ts`). */
const SOURCES = import.meta.glob<string>('../../../../backend/app/**/*.py', {
  query: '?raw',
  import: 'default',
  eager: true,
})

/** Literals of the same shape that are no answers, each with what it is. A new one that
 *  is no answer either belongs here. */
const NOT_ANSWERS = new Set([
  // Rights (`core/permissions.py`).
  'drive.read',
  'drive.moderate',
  'drive.manage',
  'drive.connect',
  // Audit actions.
  'drive.connected',
  'drive.disconnected',
  'drive.paused',
  'drive.resumed',
  'drive.renamed',
  'drive.link_locked',
  'drive.taken_over',
  'drive.copied',
  'drive.account_identity_relearned',
  'integrations.settings_set',
  // Live event name (`messaging/live_events.py`).
  'drive.changed',
  // Log event of the worker's gauges (`worker/due.py`).
  'drive.metrics_failed',
  // A prefix Gmail's mapping compares with (`mail/gmail/mapping.py`); the family
  // `google.http_<status>` is worded with its status (`lib/errors.ts`).
  'google.http_5',
])

function backendCodes(): string[] {
  const found = new Set<string>()
  for (const text of Object.values(SOURCES))
    for (const match of text.matchAll(/["']((?:drive|google|integrations)\.[a-z_0-9]+)["']/g))
      found.add(match[1]!)
  return [...found].filter((code) => !NOT_ANSWERS.has(code)).sort()
}

describe('Drive error texts', () => {
  test('the backend is read, and its codes are found', () => {
    expect(backendCodes()).toEqual(
      expect.arrayContaining(['drive.limited', 'drive.link_exists', 'google.timeout']),
    )
  })

  test.each(['de', 'en'])('every code Drive can answer is worded in %s', (lng) => {
    const missing = backendCodes().filter((code) => !i18n.exists(`errors.${code}`, { lng }))
    expect(missing).toEqual([])
  })

  test('Google’s statuses are worded with the status', () => {
    expect(codeText(i18n.getFixedT('de'), 'google.http_503')).toBe(
      'Google hat mit Status 503 geantwortet.',
    )
  })
})
