import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'

/** The backend's source, read as text: every `board.*` code an answer can carry is a
 *  string literal there. One added without a text fails this test. */
const SOURCES = import.meta.glob<string>('../../../../backend/app/**/*.py', {
  query: '?raw',
  import: 'default',
  eager: true,
})

/** Literals of the same shape that are no answers. */
const NOT_ANSWERS = new Set([
  // Rights (`core/permissions.py`).
  'board.read',
  'board.edit',
  'board.moderate',
  'board.manage',
  'board.use',
  // Audit actions.
  'board.created',
  'board.updated',
  'board.deleted',
  'board.restored',
  'board.settings_set',
  'board.ai_lock_set',
  // A column's name in SQL (foreign keys).
  'board.id',
  // Live event name (`messaging/live_events.py`).
  'board.changed',
])

function backendCodes(): string[] {
  const found = new Set<string>()
  for (const text of Object.values(SOURCES))
    for (const match of text.matchAll(/["'](board\.[a-z_0-9]+)["']/g)) found.add(match[1]!)
  return [...found].filter((code) => !NOT_ANSWERS.has(code)).sort()
}

describe('whiteboard error texts', () => {
  test('the backend is read, and its codes are found', () => {
    expect(backendCodes()).toEqual(expect.arrayContaining(['board.full', 'board.item_conflict']))
  })

  test.each(['de', 'en'])('every code is worded in %s', (lng) => {
    expect(backendCodes().filter((code) => !i18n.exists(`errors.${code}`, { lng }))).toEqual([])
  })
})
