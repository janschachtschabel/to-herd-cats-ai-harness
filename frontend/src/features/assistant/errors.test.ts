import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'

/** The backend's source, read as text (as `features/drive/errors.test.ts`): a code of the
 *  AI chat added there without a text fails this test. */
const SOURCES = import.meta.glob<string>('../../../../backend/app/**/*.py', {
  query: '?raw',
  import: 'default',
  eager: true,
})
/** The audit action. */
const NOT_ANSWERS = new Set(['assistant.set'])

const codes = [
  ...new Set(
    Object.values(SOURCES).flatMap((text) =>
      [...text.matchAll(/["'](assistant\.[a-z_]+)["']/g)].map((match) => match[1]!),
    ),
  ),
].filter((code) => !NOT_ANSWERS.has(code))

describe('error texts of the AI chat', () => {
  test.each(['de', 'en'])('every code is worded in %s', (lng) => {
    expect(codes).toContain('assistant.chat_busy')
    expect(codes.filter((code) => !i18n.exists(`errors.${code}`, { lng }))).toEqual([])
  })
})
