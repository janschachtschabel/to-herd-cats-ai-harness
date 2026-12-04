import { afterEach, describe, expect, test } from 'vitest'
import i18n, { setLocale } from '@/lib/i18n'
import { ApiError } from './api'
import { codeText, errorMessage } from './errors'

describe('errorMessage', () => {
  afterEach(() => setLocale('de'))

  // A store that does not answer (S3, plan M9 Task 14) and an installation in
  // maintenance (Task 12) are temporary: say so, in both languages.
  test.each([
    ['storage.unavailable', 503],
    ['maintenance.active', 503],
    ['rate.limited', 429],
    ['attachment.rejected_by_scan', 422],
    ['attachment.scan_unavailable', 503],
    // Changing and deleting calendar events (plan M10 Task 3b).
    ['event.private', 403],
    ['event.visibility_organiser_only', 403],
    ['event.version_conflict', 409],
    ['event.occurrence_overridden', 409],
    ['event.occurrence_required', 422],
    ['event.occurrence_unknown', 422],
    ['event.scope_invalid', 422],
    ['event.too_many_dates', 422],
    // Importing and exporting iCalendar files (plan M10 Task 7b).
    ['calendar.import_too_large', 413],
    ['calendar.import_too_costly', 422],
    ['calendar.secret_key_missing', 503],
  ])('%s has its own text', (code, status) => {
    const t = i18n.t.bind(i18n)
    for (const locale of ['de', 'en'] as const) {
      setLocale(locale)
      const text = errorMessage(t, new ApiError(code, status))
      expect(text).not.toBe(t('errors.generic'))
      expect(text).toBe(t(`errors.${code}`))
    }
  })
})

describe('code families', () => {
  afterEach(() => setLocale('de'))

  // A calendar provider's HTTP status (plan M10 task 15, review R15-9): worded with the
  // status it names, in both languages, also where only the code is known.
  test('calendar_sync.http_<status> names its status', () => {
    const t = i18n.t.bind(i18n)
    for (const locale of ['de', 'en'] as const) {
      setLocale(locale)
      const text = errorMessage(t, new ApiError('calendar_sync.http_503', 502))
      expect(text).not.toBe(t('errors.generic'))
      expect(text).toContain('503')
      expect(codeText(t, 'calendar_sync.http_404')).toContain('404')
    }
    expect(codeText(t, 'calendar_sync.http_abc')).toBe('')
  })
})

describe('codes worded by a detail', () => {
  afterEach(() => setLocale('de'))

  // A two-way link too large or gone is read-only here (module review M10b, A-5): the
  // refusal names the link's state in `details.state`, and the text says why.
  test('calendar.read_only says a linked calendar is too large or gone', () => {
    const t = i18n.t.bind(i18n)
    for (const locale of ['de', 'en'] as const) {
      setLocale(locale)
      const plain = errorMessage(t, new ApiError('calendar.read_only', 409))
      expect(plain).toBe(t('errors.calendar.read_only'))
      for (const state of ['too_large', 'gone']) {
        const error = new ApiError('calendar.read_only', 409, undefined, null, { state })
        const text = errorMessage(t, error)
        expect(text).toBe(t(`errors.calendar.read_only_state.${state}`))
        expect(text).not.toBe(plain)
      }
      const unknown = new ApiError('calendar.read_only', 409, undefined, null, { state: 'odd' })
      expect(errorMessage(t, unknown)).toBe(plain)
    }
  })
})
