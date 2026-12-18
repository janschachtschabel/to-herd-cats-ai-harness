import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'

/** The backend's source, read as text: every `skill_library.*` code an answer can carry
 *  is a string literal there; a code added there without a de/en text fails this test
 *  (plan Schlusspaket, global constraints). */
const SOURCES = import.meta.glob<string>('../../../../../backend/app/**/*.py', {
  query: '?raw',
  import: 'default',
  eager: true,
})

function backendCodes(): string[] {
  const found = new Set<string>()
  for (const text of Object.values(SOURCES))
    for (const match of text.matchAll(/["'](skill_library\.[a-z_0-9]+)["']/g)) found.add(match[1]!)
  return [...found].sort()
}

describe('skill library error texts', () => {
  test('the backend is read, and its codes are found', () => {
    expect(backendCodes()).toEqual(['skill_library.name_mismatch', 'skill_library.not_found'])
  })

  test.each(['de', 'en'])('every code is worded in %s', (lng) => {
    const missing = backendCodes().filter((code) => !i18n.exists(`errors.${code}`, { lng }))
    expect(missing).toEqual([])
  })
})
