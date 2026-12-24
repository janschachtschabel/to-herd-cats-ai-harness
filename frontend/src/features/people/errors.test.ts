import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'

/** The backend's source, read as text: every `people.*` and `users.photo_*` code an
 *  answer can carry is a string literal there (as `features/drive/errors.test.ts`). */
const SOURCES = import.meta.glob<string>('../../../../backend/app/**/*.py', {
  query: '?raw',
  import: 'default',
  eager: true,
})

function backendCodes(): string[] {
  const found = new Set<string>()
  for (const text of Object.values(SOURCES))
    for (const match of text.matchAll(/["'](people\.[a-z_0-9]+|users\.photo_[a-z_0-9]+)["']/g))
      found.add(match[1]!)
  return [...found].sort()
}

describe('the texts of profiles', () => {
  test('the backend is read, and its codes are found', () => {
    expect(backendCodes()).toEqual(
      expect.arrayContaining(['people.not_found', 'users.photo_bytes', 'users.photo_type']),
    )
  })

  test.each(['de', 'en'])('every code is worded in %s', (lng) => {
    expect(backendCodes().filter((code) => !i18n.exists(`errors.${code}`, { lng }))).toEqual([])
  })
})
