import { describe, expect, test } from 'vitest'
import { makeAttachment } from '@/test/api'
import { withFiles } from './message'
import { readingOf } from './reading'
import type { ChatFile } from './store'

const file = (overrides: Partial<ChatFile> = {}): ChatFile => ({
  key: 'f1',
  name: 'a.txt',
  attachment: makeAttachment({ id: 'a-1', filename: 'a.txt' }),
  locked: false,
  error: null,
  ...overrides,
})
const converted = (state: 'queued' | 'done' | 'failed', switchedOff = false) =>
  file({
    attachment: makeAttachment({
      conversion: {
        state,
        error_code: null,
        truncated: false,
        converted_at: null,
        version: 1,
        switched_off: switchedOff,
      },
    }),
  })

describe('files of a chat', () => {
  test('a refused or unfinished file is not named in the message', () => {
    const files = [file(), file({ attachment: null }), file({ attachment: null, error: 'x' })]
    expect(withFiles(' Lies das ', files)).toBe('Lies das\n\n[a.txt](/api/attachments/a-1)')
    expect(withFiles('', files)).toBe('[a.txt](/api/attachments/a-1)')
    expect(withFiles('Nur Text', [])).toBe('Nur Text')
  })

  test('a name cannot end the link or format it', () => {
    const named = file({ attachment: makeAttachment({ id: 'a-1', filename: 'x](evil)_*.md' }) })
    expect(withFiles('', [named])).toBe('[x)(evil)\\_\\*.md](/api/attachments/a-1)')
  })

  test('each state says whether the AI can read the file', () => {
    expect(readingOf(file({ attachment: null }))).toBe('uploading')
    expect(readingOf(file({ attachment: null, error: 'x' }))).toBe('refused')
    expect(readingOf(converted('queued'))).toBe('converting')
    expect(readingOf(converted('queued'), { state: 'done', answers: 1 })).toBe('readable')
    expect(readingOf(converted('failed'))).toBe('unreadable')
    // A PDF where nobody converts: it would wait for ever.
    expect(readingOf(converted('queued', true))).toBe('unreadable')
    expect(readingOf(file({ attachment: makeAttachment({ conversion: null }) }))).toBe('unreadable')
    expect(readingOf(file({ attachment: makeAttachment({ no_ai: true }) }))).toBe('locked')
    // The page for loose files, or one's whole space, is locked.
    expect(readingOf({ ...converted('done'), locked: true })).toBe('locked')
  })
})
