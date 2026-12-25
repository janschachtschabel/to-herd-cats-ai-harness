import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'
import { codeText } from '@/lib/errors'

/** The backend's source, read as text: every `mail.*` and `mailbox.*` code an answer, a
 *  mailbox's `last_code` or a mail's `problems` can carry is a string literal there
 *  (Tasks 8 to 15b). A code added there without a text fails this test (M11 task 16,
 *  as Drive's `errors.test.ts`). */
const SOURCES = import.meta.glob<string>('../../../../backend/app/**/*.py', {
  query: '?raw',
  import: 'default',
  eager: true,
})

/** Literals of the same shape that are no answers, each with what it is. A new one that
 *  is no answer either belongs here. */
const NOT_ANSWERS = new Set([
  // Rights (`core/permissions.py`).
  'mail.read',
  'mail.send',
  'mail.moderate',
  'mail.manage',
  'mail.connect',
  // What a task may wait for (`automations/models.EventType`).
  'mail.received',
  // Audit actions.
  'mail.connected',
  'mail.disconnected',
  'mail.changed',
  'mail.paused',
  'mail.resumed',
  'mail.access_lost',
  'mail.sent',
  'mail.taken_over',
  'mail.unknown_discarded',
  // Log events (ids, counts and codes only).
  'mail.intake_refused',
  'mail.intake_poll_failed',
  'mail.intake_round_failed',
  'mail.intake_skipped',
  'mail.metrics_failed',
  'mail.parse_failed',
  'mail.wire_failed',
  // Codes a run's model reads in a tool result (`agents/toolbox/mail_writing.py`,
  // `mail_send_tool.py`), never an API answer.
  'mail.no_origin',
  'mail.mailbox_mismatch',
  'mail.reply_ambiguous',
  'mail.draft_not_open',
  // A foreign key's column (`ForeignKey("mailbox.id")`).
  'mailbox.id',
])

function backendCodes(): string[] {
  const found = new Set<string>()
  for (const text of Object.values(SOURCES))
    for (const match of text.matchAll(/["']((?:mail|mailbox)\.[a-z_0-9]+)["']/g))
      found.add(match[1]!)
  return [...found].filter((code) => !NOT_ANSWERS.has(code)).sort()
}

describe('mail error texts', () => {
  test('the backend is read, and its codes are found', () => {
    expect(backendCodes()).toEqual(
      expect.arrayContaining([
        'mail.limited',
        'mail.draft_stale',
        'mail.already_taken',
        'mail.ref_moved',
        'mailbox.secret_required',
      ]),
    )
  })

  test.each(['de', 'en'])('every code mail can answer is worded in %s', (lng) => {
    const missing = backendCodes().filter((code) => !i18n.exists(`errors.${code}`, { lng }))
    expect(missing).toEqual([])
  })

  test('a code that ends in a plural word is worded as itself', () => {
    expect(codeText(i18n.getFixedT('de'), 'mail.recipients_too_many')).toContain('Empfänger')
  })
})
