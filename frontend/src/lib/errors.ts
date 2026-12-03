import type { TFunction } from 'i18next'
import { ApiError } from './api'

/** Code families worded by the value they carry: `calendar_sync.http_<status>`
 *  (a calendar provider's answer, plan M10 task 15) names its status. */
const FAMILIES: readonly { pattern: RegExp; key: string; value: string }[] = [
  {
    pattern: /^calendar_sync\.http_(\d{3})$/,
    key: 'errors.calendar_sync.http_status',
    value: 'status',
  },
]

/** A backend code's own text, also of a family; '' when it has none. */
export function codeText(t: TFunction, code: string): string {
  for (const family of FAMILIES) {
    const found = family.pattern.exec(code)
    if (found) return t(family.key, { [family.value]: found[1] })
  }
  return t(`errors.${code}`, { defaultValue: '' })
}

/** A translated sentence for an error: the backend code's own text if there is one. */
export function errorMessage(t: TFunction, error: unknown): string {
  if (error instanceof ApiError) {
    const own = codeText(t, error.code)
    if (own) return own
    if (error.status === 403) return t('errors.forbidden')
    if (error.status === 404) return t('errors.notFound')
    if (error.status === 413) return t('errors.tooLarge')
    if (error.status === 415) return t('errors.unsupportedType')
    return t('errors.generic')
  }
  return t('errors.network')
}

/** What the backend said, for the small print: its message and the trace id. */
export function errorDetails(error: unknown): { message: string; traceId: string | null } | null {
  if (!(error instanceof ApiError)) return null
  return { message: error.message, traceId: error.traceId }
}
