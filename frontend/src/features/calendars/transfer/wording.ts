import type { TFunction } from 'i18next'
import { ApiError } from '@/lib/api'
import { errorMessage } from '@/lib/errors'

export interface SkippedLine {
  code: string
  count: number
  text: string
}

/** What an import left out, one line per code (`ical.*`) in the server's order, each
 *  with its own sentence; a code this build does not know yet is named as it is. */
export function skippedLines(t: TFunction, skipped: Record<string, number>): SkippedLine[] {
  return Object.entries(skipped).map(([code, count]) => ({
    code,
    count,
    text: t(`calendars.importSkipped.${code}`, {
      defaultValue: t('calendar.transfer.unknownCode', { code }),
    }),
  }))
}

/** A refused import: a body over the limit is the calendar's own 413 whichever layer
 *  refused it (the body limit answers `request.too_large`). */
export function importError(t: TFunction, error: unknown): string {
  if (error instanceof ApiError && error.status === 413) {
    return t('errors.calendar.import_too_large')
  }
  return errorMessage(t, error)
}
