import type { TFunction } from 'i18next'
import { ApiError } from '@/lib/api'
import { errorMessage } from '@/lib/errors'
import type { Subscription } from './queries'

const HTTP = /^subscription\.http_(\d{3})$/

/** Why the last fetch failed: its code worded (`subscription.*`, the
 *  `subscription.http_<status>` family by the status it names, or an import code such
 *  as `calendar.import_too_costly`); a code this build does not know is named. */
export function lastCodeText(t: TFunction, code: string): string {
  const http = HTTP.exec(code)
  if (http) return t('calendar.subscriptions.httpStatus', { status: http[1] })
  return t(`errors.${code}`, {
    defaultValue: t('calendar.subscriptions.unknownCode', { code }),
  })
}

/** A refused subscribe or change. Without the installation's key the address cannot be
 *  stored (it is kept encrypted): said for subscriptions, not in the AI's words. */
export function subscriptionError(t: TFunction, error: unknown): string {
  if (error instanceof ApiError && error.code === 'secrets.key_missing') {
    return t('calendar.subscriptions.keyMissing')
  }
  return errorMessage(t, error)
}

export type SubscriptionState = 'paused' | 'waiting' | 'active'

/** Paused (by a moderator or after five failures in a row), not fetched yet, or
 *  active. */
export function stateOf(subscription: Subscription): SubscriptionState {
  if (subscription.paused_at !== null) return 'paused'
  if (subscription.fetched_at === null && subscription.last_code === null) return 'waiting'
  return 'active'
}
