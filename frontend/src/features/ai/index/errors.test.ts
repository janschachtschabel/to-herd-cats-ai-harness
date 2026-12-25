import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'

/** The backend's source, read as text: every `embedding_index.*`, `embedding_model.*` and
 *  `search.*` code an answer can carry is a string literal there. A code added there without a text fails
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
  // The audit actions of the model's installation, and its log events.
  'embedding_model.install_started',
  'embedding_model.install_cancelled',
  'embedding_model.load_retried',
  'embedding_model.removed',
  'embedding_model.installed',
  'embedding_model.cancelled',
  // The audit target's column name in a query.
  'embedding_index.id',
  // Log events of the embedder (`search/embedder.py`); why a load failed is worded on
  // the page (`ai.index.loadProblems`, below).
  'search.model_loaded',
  'search.load_unmarked',
  'search.load_interrupted',
  'search.memory_low',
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
    for (const match of text.matchAll(
      /["']((?:embedding_index|embedding_model|search)\.[a-z_]+)["']/g,
    ))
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

  test.each(['de', 'en'])('what keeps the model away is worded with its numbers in %s', (lng) => {
    const keys = [
      ...['memory_low', 'runtime_missing', 'model_unreadable', 'load_interrupted'].map(
        (c) => `loadProblems.search.${c}`,
      ),
      ...['memory_low', 'disk_low', 'not_writable', 'runtime_missing'].map(
        (c) => `obstacles.embedding_model.${c}`,
      ),
    ]
    expect(keys.filter((key) => !i18n.exists(`ai.index.${key}`, { lng }))).toEqual([])
  })
})
