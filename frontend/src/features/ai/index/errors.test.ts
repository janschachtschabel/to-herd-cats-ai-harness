import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'

/** The backend's source, read as text: every `embedding_index.*` and `search.*` code an
 *  answer can carry is a string literal there. A code added there without a text fails
 *  this test (as the setup's `errors.test.ts`). */
const SOURCES = import.meta.glob<string>('../../../../../backend/app/**/*.py', {
  query: '?raw',
  import: 'default',
  eager: true,
})

/** Literals of the same shape that are no answers, each with what it is. */
const NOT_ANSWERS = new Set([
  // The audit action of „Neu indexieren“ (worded in audit.json).
  'embedding_index.started',
  // The audit target's column name in a query.
  'embedding_index.id',
  // Log events of the embedder (`search/embedder.py`).
  'search.model_loaded',
  'search.model_unreadable',
  'search.runtime_missing',
  // Log events of the query's vector (`search/near.py`).
  'search.query_embedding_failed',
  'search.generation_lookup_failed',
  'search.warming_skipped',
])

function backendCodes(): string[] {
  const found = new Set<string>()
  for (const text of Object.values(SOURCES))
    for (const match of text.matchAll(/["']((?:embedding_index|search)\.[a-z_]+)["']/g))
      found.add(match[1]!)
  return [...found].filter((code) => !NOT_ANSWERS.has(code)).sort()
}

describe('semantic index error texts', () => {
  test('the backend is read, and its codes are found', () => {
    expect(backendCodes()).toEqual(
      expect.arrayContaining([
        'embedding_index.building',
        'embedding_index.model_missing',
        'search.model_missing',
      ]),
    )
  })

  test.each(['de', 'en'])('every code is worded in %s', (lng) => {
    const missing = backendCodes().filter((code) => !i18n.exists(`errors.${code}`, { lng }))
    expect(missing).toEqual([])
  })
})
