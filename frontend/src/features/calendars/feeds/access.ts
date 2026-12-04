import type { TFunction } from 'i18next'
import { ApiError, type Schemas } from '@/lib/api'
import { errorMessage } from '@/lib/errors'

/** Where a calendar client fetches the feed, with HTTP Basic: any user name (the
 *  feed's id is offered), the token as the password (plan M10 decision 11). */
export function feedAddress(origin: string, feedId: string): string {
  return `${origin}/api/calendar/feeds/${encodeURIComponent(feedId)}.ics`
}

export interface FeedValues {
  /** '' is „Meine Termine“ (the events one organises or is invited to). */
  calendar_id: string
  busy_only: boolean
  /** A person with TOTP: a current code (empty otherwise, then not sent). */
  second_factor_code: string
}

export const EMPTY_FEED: FeedValues = { calendar_id: '', busy_only: false, second_factor_code: '' }

export function feedBody(values: FeedValues): Schemas['FeedIn'] {
  const code = values.second_factor_code.trim()
  return {
    calendar_id: values.calendar_id || null,
    busy_only: values.busy_only,
    ...(code ? { second_factor_code: code } : {}),
  }
}

/** A refused new feed. A busy-only feed needs the installation's key (its events go
 *  under UIDs made with it): said for feeds, not in an event's words. */
export function feedError(t: TFunction, error: unknown): string {
  if (error instanceof ApiError && error.code === 'calendar.secret_key_missing') {
    return t('calendar.feeds.keyMissing')
  }
  return errorMessage(t, error)
}
