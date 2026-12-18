import { describe, expect, test } from 'vitest'
import { ANCHORS, DOCS, docLanguage, docUrl, type DocLanguage } from './docs'

// Every document of both languages, read as text (plan zweisprachige Doku, decision 6).
const FILES = import.meta.glob<string>('../../../../../docs/**/*.md', {
  query: '?raw',
  import: 'default',
  eager: true,
})

function text(path: string): string | undefined {
  return FILES[`../../../../../${path}`]
}

/** GitHub's anchors of a Markdown file's headings (as `tests/test_doc_links.py`):
 *  lower case, letters, digits, spaces, `-` and `_` kept, spaces as `-`, a repeated
 *  one numbered. Headings inside fenced code are none. */
function anchorsOf(markdown: string): Set<string> {
  const seen = new Map<string, number>()
  const out = new Set<string>()
  let fenced = false
  for (const line of markdown.split('\n')) {
    if (/^\s*(```|~~~)/.test(line)) fenced = !fenced
    const heading = !fenced && /^#{1,6}\s+(.*?)\s*#*\s*$/.exec(line)
    if (!heading) continue
    const plain = (heading[1] ?? '').replace(/`/g, '').normalize('NFC').toLowerCase()
    const base = [...plain]
      .filter((c) => /[\p{L}\p{N} _-]/u.test(c))
      .join('')
      .replace(/ /g, '-')
    const count = seen.get(base) ?? 0
    seen.set(base, count + 1)
    out.add(count === 0 ? base : `${base}-${count}`)
  }
  return out
}

const LANGUAGES: DocLanguage[] = ['en', 'de']

describe('help links', () => {
  test.each(LANGUAGES)('every document exists in %s', (language) => {
    for (const paths of Object.values(DOCS)) {
      expect(text(paths[language]), paths[language]).toBeDefined()
    }
  })

  test.each(LANGUAGES)('every anchor names a heading of its document in %s', (language) => {
    for (const [name, anchor] of Object.entries(ANCHORS)) {
      const path = DOCS[anchor.doc][language]
      const anchors = anchorsOf(text(path) ?? '')
      expect(anchors.has(anchor[language]), `${name}: ${path}#${anchor[language]}`).toBe(true)
    }
  })

  test('a link follows the reader language, English unless German', () => {
    expect(docLanguage('de')).toBe('de')
    expect(docLanguage('de-AT')).toBe('de')
    expect(docLanguage('en')).toBe('en')
    expect(docLanguage('fr')).toBe('en')
    expect(docLanguage(undefined)).toBe('en')
    expect(docUrl('backup', 'en', 'demoData')).toMatch(/\/blob\/main\/docs\/BACKUP\.md#demo-data$/)
    expect(docUrl('backup', 'de', 'demoData')).toMatch(
      /\/blob\/main\/docs\/de\/SICHERUNG\.md#demo-daten$/,
    )
    expect(docUrl('configuration', 'de')).toMatch(/docs\/de\/KONFIGURATION\.md$/)
  })
})
