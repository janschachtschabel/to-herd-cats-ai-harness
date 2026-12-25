import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'

/** The backend's source, read as text: every `backup_drive.*` and `sealing.*` code an
 *  answer, `problem`, `last_code` or `fetch_code` can carry is a string literal there. */
const SOURCES = import.meta.glob<string>('../../../../../backend/app/**/*.py', {
  query: '?raw',
  import: 'default',
  eager: true,
})

const NOT_ANSWERS = new Set([
  // Log events of the worker.
  'backup_drive.clear_failed',
  'backup_drive.copy_failed',
  'backup_drive.fetch_failed',
  'backup_drive.round_failed',
  'backup_drive.unexpected',
  // The base class's own code; every error raised is one of its children.
  'sealing.failed',
])

function backendCodes(): string[] {
  const found = new Set<string>()
  for (const text of Object.values(SOURCES))
    for (const match of text.matchAll(/["']((?:backup_drive|sealing)\.[a-z_]+)["']/g))
      found.add(match[1]!)
  return [...found].filter((code) => !NOT_ANSWERS.has(code)).sort()
}

describe('texts of the codes of the copies in Google Drive', () => {
  test('the backend is read, and its codes are found', () => {
    expect(backendCodes()).toEqual(
      expect.arrayContaining(['backup_drive.drive_full', 'sealing.key_wrong']),
    )
  })

  test.each(['de', 'en'])('every code is worded in %s', (lng) => {
    const codes = [...backendCodes(), 'secrets.key_missing', 'connector.oauth_unconfigured']
    expect(codes.filter((code) => !i18n.exists(`errors.${code}`, { lng }))).toEqual([])
  })
})
