// Review of plan M10 task 20 (R20-2): a token now reads calendars over `/mcp` (every
// mode, agent tokens too; a personal token for "all my spaces" her own personal
// calendar in full), but the dialog that makes one still names pages, tickets and
// spaces only, and so does an external agent's level 1.
import { describe, expect, it } from 'vitest'
import deExternal from '@/locales/de/external.json'
import deTokens from '@/locales/de/tokens.json'
import enExternal from '@/locales/en/external.json'
import enTokens from '@/locales/en/tokens.json'

const DE = /Kalender|Termine/
const EN = /calendars|events/i

function texts(node: unknown): string[] {
  if (typeof node === 'string') return [node]
  return Object.values(node as Record<string, unknown>).flatMap(texts)
}

describe('what a token reads, as the person is told', () => {
  it('names calendars where a read token is explained', () => {
    const de = texts(deTokens).filter((text) => text.startsWith('Suchen und lesen'))
    const en = texts(enTokens).filter((text) => text.startsWith('Search and read'))
    expect(de).toHaveLength(1)
    expect(en).toHaveLength(1)
    expect(de[0]).toMatch(DE)
    expect(en[0]).toMatch(EN)
  })

  it('names calendars where an external agent on level 1 is explained', () => {
    const de = texts(deExternal).filter((text) => text.startsWith('Liest Seiten und Tickets'))
    expect(de).toHaveLength(1)
    expect(de[0]).toMatch(DE)
    const en = texts(enExternal).filter((text) => /^Reads pages and tickets/.test(text))
    expect(en).toHaveLength(1)
    expect(en[0]).toMatch(EN)
  })
})
