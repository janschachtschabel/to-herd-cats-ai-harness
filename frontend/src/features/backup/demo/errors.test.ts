import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'

/** The backend's source, read as text: every `demo.*` code an answer or a load's
 *  `error_code` can carry is a string literal there. A code added there without a text
 *  fails this test (plan Schlusspaket Task 4, as Drive's `errors.test.ts`). */
const SOURCES = import.meta.glob<string>('../../../../../backend/app/**/*.py', {
  query: '?raw',
  import: 'default',
  eager: true,
})

/** Literals of the same shape that are no answers, each with what it is. */
const NOT_ANSWERS = new Set([
  // The word typed to confirm (`demo/service.CONFIRM`) and the people's mail domain.
  'demo.example',
  // Audit actions.
  'demo.load_requested',
  'demo.loaded',
  'demo.load_failed',
  'demo.people_locked',
  // Log events of the runner.
  'demo.load_broke',
  'demo.load_superseded',
])

function backendCodes(): string[] {
  const found = new Set<string>()
  for (const text of Object.values(SOURCES))
    for (const match of text.matchAll(/["'](demo\.[a-z_]+)["']/g)) found.add(match[1]!)
  return [...found].filter((code) => !NOT_ANSWERS.has(code)).sort()
}

describe('demo error texts', () => {
  test('the backend is read, and its codes are found', () => {
    expect(backendCodes()).toEqual(
      expect.arrayContaining(['demo.running', 'demo.worker_missing', 'demo.password_invalid']),
    )
  })

  test.each(['de', 'en'])('every code the demo can answer is worded in %s', (lng) => {
    const missing = backendCodes().filter((code) => !i18n.exists(`errors.${code}`, { lng }))
    expect(missing).toEqual([])
  })
})
