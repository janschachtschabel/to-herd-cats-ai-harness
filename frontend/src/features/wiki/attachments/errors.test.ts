import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'

/** The backend's source, read as text: every `attachment.*` and `conversion.*` code an
 *  answer or a conversion's `error_code` can carry is a string literal there. A code
 *  added there without a text fails this test (as `features/drive/errors.test.ts`). */
const SOURCES = import.meta.glob<string>('../../../../../backend/app/**/*.py', {
  query: '?raw',
  import: 'default',
  eager: true,
})

/** Literals of the same shape that are no answers, each with what it is. A new one that
 *  is no answer either belongs here. */
const NOT_ANSWERS = new Set([
  // A foreign key's target (`wiki/conversion_models.py`).
  'attachment.id',
  // Audit actions.
  'attachment.uploaded',
  'attachment.deleted',
  'attachment.ai_lock_set',
  'attachment.conversion_retried',
  'attachment.taken_over',
  'attachment.renamed',
  'attachment.replaced',
  // Log events of the conversion and its worker loop (`conversion/bounded.py`,
  // `conversion/leftovers.py`, `worker/conversion.py`, `worker/due.py`).
  'conversion.child_failed',
  'conversion.child_left',
  'conversion.round_failed',
  'conversion.unexpected',
  'conversion.metrics_failed',
])

function backendCodes(): string[] {
  const found = new Set<string>()
  for (const text of Object.values(SOURCES))
    for (const match of text.matchAll(/["']((?:attachment|conversion)\.[a-z_0-9]+)["']/g))
      found.add(match[1]!)
  return [...found].filter((code) => !NOT_ANSWERS.has(code)).sort()
}

describe('attachment and conversion texts', () => {
  test('the backend is read, and its codes are found', () => {
    expect(backendCodes()).toEqual(
      expect.arrayContaining([
        'attachment.not_converted',
        'attachment.title_invalid',
        'conversion.too_costly',
        'conversion.unavailable',
      ]),
    )
  })

  test.each(['de', 'en'])('every code is worded in %s', (lng) => {
    const missing = backendCodes().filter((code) => !i18n.exists(`errors.${code}`, { lng }))
    expect(missing).toEqual([])
  })
})
