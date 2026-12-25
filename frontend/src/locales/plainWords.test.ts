import { expect, test } from 'vitest'

/** Every text of the interface with its key. */
const files = import.meta.glob('./*/*.json', { eager: true, import: 'default' })

function texts(value: unknown, path: string): [string, string][] {
  if (typeof value === 'string') return [[path, value]]
  return Object.entries(value as Record<string, unknown>).flatMap(([key, inner]) =>
    texts(inner, `${path}.${key}`),
  )
}

// Words of the operator's trade that a person who only uses the app does not know
// (review of the usability, B12): the background service, a second place.
test('no text calls the background service a worker or a second place offsite', () => {
  const found = Object.entries(files)
    .flatMap(([file, value]) => texts(value, file))
    .filter(([, text]) => /\bworker'?s?\b|\boffsite\b/i.test(text.replace('background worker', '')))
  expect(found).toEqual([])
})
