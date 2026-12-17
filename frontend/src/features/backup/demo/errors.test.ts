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

/** Reasons the demo's own checks give a refused password (`_invalid("…")` in
 *  `backend/app/demo`): `details.reason`, worded by the dialog (review RM-2). */
function invalidReasons(): string[] {
  const found = new Set<string>()
  for (const [path, text] of Object.entries(SOURCES))
    if (path.includes('/backend/app/demo/'))
      for (const match of text.matchAll(/_invalid\(\s*["']([a-z_.]+)["']/g)) found.add(match[1]!)
  return [...found].sort()
}

/** The length the backend asks (`core/password_rule.PASSWORD_MIN_LENGTH`). */
function minimumLength(): number {
  const rule = Object.entries(SOURCES).find(([path]) =>
    path.endsWith('/backend/app/core/password_rule.py'),
  )?.[1]
  return Number(/PASSWORD_MIN_LENGTH = (\d+)/.exec(rule ?? '')?.[1])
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

  test.each(['de', 'en'])('every reason of a refused password is worded in %s', (lng) => {
    const reasons = invalidReasons()
    expect(reasons).toContain('auth.password_too_short')
    expect(reasons.filter((reason) => !i18n.exists(`errors.${reason}`, { lng }))).toEqual([])
  })

  test.each(['de', 'en'])("the length rule names the backend's length in %s", (lng) => {
    const length = minimumLength()
    expect(length).toBeGreaterThan(0)
    expect(i18n.t('errors.auth.password_too_short', { lng })).toContain(String(length))
    expect(i18n.t('backup.demo.dialog.passwordHelp', { lng })).toContain(String(length))
  })
})
