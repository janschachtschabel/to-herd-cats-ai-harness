import { expect, test } from 'vitest'
import i18n from '@/lib/i18n'

/** Every `obsidian.*` and `vault.*` code the backend can answer is a literal there. */
const SOURCES = import.meta.glob<string>('../../../../../backend/app/**/*.py', {
  query: '?raw',
  import: 'default',
  eager: true,
})

/** Literals of the same shape that are no answers: rights and audit actions. */
const NOT_ANSWERS = new Set(['obsidian.connect', 'obsidian.manage'])

const codes = [
  ...new Set(
    Object.values(SOURCES).flatMap((text) =>
      [...text.matchAll(/["']((?:obsidian|vault)\.[a-z_]+)["']/g)].map((match) => match[1]!),
    ),
  ),
].filter((code) => !NOT_ANSWERS.has(code))

test.each(['de', 'en'])('every code a vault can meet is worded in %s', (lng) => {
  expect(codes).toContain('obsidian.key_invalid')
  expect(codes).toContain('vault.path_taken')
  expect(codes.filter((code) => !i18n.exists(`errors.${code}`, { lng }))).toEqual([])
})
