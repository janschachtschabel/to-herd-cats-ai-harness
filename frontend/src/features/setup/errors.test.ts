import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'

/** The backend's source, read as text: every `setup.*` code an answer can carry is a
 *  string literal there. A code added there without a text fails this test (plan
 *  Einrichtungsassistent, as the demo's `errors.test.ts`). */
const SOURCES = import.meta.glob<string>('../../../../backend/app/**/*.py', {
  query: '?raw',
  import: 'default',
  eager: true,
})

/** Literals of the same shape that are no answers, each with what it is. */
const NOT_ANSWERS = new Set([
  // The start's warning when the wizard cannot open (`orgs/service.ensure_bootstrap`).
  'setup.unavailable',
  // The start's warning when it begins before the wizard's migration (review SB-4).
  'setup.not_migrated',
  // The start's warning when HERD_BOOTSTRAP_* make nobody after the setup (review SB-5).
  'setup.closed_without_people',
  // The log line of a process that waited for its migration and judged afresh (SU-1).
  'setup.caught_up',
])

function backendCodes(): string[] {
  const found = new Set<string>()
  for (const text of Object.values(SOURCES))
    for (const match of text.matchAll(/["'](setup\.[a-z_]+)["']/g)) found.add(match[1]!)
  return [...found].filter((code) => !NOT_ANSWERS.has(code)).sort()
}

describe('setup error texts', () => {
  test('the backend is read, and its codes are found', () => {
    expect(backendCodes()).toEqual(
      expect.arrayContaining([
        'setup.code_invalid',
        'setup.completed',
        'setup.limited',
        'setup.not_found',
      ]),
    )
  })

  test.each(['de', 'en'])('every code the wizard can answer is worded in %s', (lng) => {
    const missing = backendCodes().filter((code) => !i18n.exists(`errors.${code}`, { lng }))
    expect(missing).toEqual([])
  })
})
