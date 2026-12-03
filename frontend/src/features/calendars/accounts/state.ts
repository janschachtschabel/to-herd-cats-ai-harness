import type { TFunction } from 'i18next'
import type { Schemas } from '@/lib/api'
import { codeText } from '@/lib/errors'

type AccountLike = Pick<Schemas['AccountOut'], 'provider' | 'state' | 'last_code'>

/** How an account stands, as the person reads it: syncing, failing (still tried),
 *  waiting for her consent at Google (a new Google account), to be connected again
 *  (refused, its app moved, another Google account), paused by herself, or paused for
 *  her (the organisation's switch is off, or she may not sync now). */
export type AccountState =
  'active' | 'failing' | 'consent' | 'reconnect' | 'paused_by_me' | 'paused'

export const PAUSED_BY_PERSON = 'calendar_sync.paused_by_person'

export function stateOf(account: AccountLike): AccountState {
  if (account.state === 'failing') return 'failing'
  if (account.state === 'needs_reconnect') {
    return account.provider === 'google' && account.last_code === null ? 'consent' : 'reconnect'
  }
  if (account.state === 'paused') {
    return account.last_code === PAUSED_BY_PERSON ? 'paused_by_me' : 'paused'
  }
  return 'active'
}

/** What is offered on an account in a state; `syncing`: the person holds
 *  `calendar.sync` (`/auth/me`). Letting go and her own pause need no right. */
export function offers(state: AccountState, syncing: boolean, provider: string) {
  const running = state === 'active' || state === 'failing'
  return {
    syncNow: syncing && running,
    pause: running || state === 'paused',
    resume: syncing && state === 'paused_by_me',
    consent: syncing && provider === 'google' && (state === 'consent' || state === 'reconnect'),
    password: syncing && provider === 'caldav',
    pick: syncing && state !== 'consent' && state !== 'reconnect',
    disconnect: true,
  }
}

export const PROVIDER_NAMES: Readonly<Record<string, string>> = {
  google: 'Google',
  caldav: 'CalDAV',
}

export function providerName(provider: string): string {
  return PROVIDER_NAMES[provider] ?? provider
}

/** „Google“, or „CalDAV · host“ (the server's host; never the user name). */
export function accountTitle(account: Pick<Schemas['AccountOut'], 'provider' | 'origins'>) {
  const name = providerName(account.provider)
  const first = account.origins[0]
  if (account.provider === 'google' || !first) return name
  try {
    return `${name} · ${new URL(first).host}`
  } catch {
    return name
  }
}

/** A sync code in words (`calendar_sync.http_<status>` by its status); a code this
 *  build does not know is named. */
export function syncCodeText(t: TFunction, code: string): string {
  return codeText(t, code) || t('calendar.accounts.unknownCode', { code })
}

/** How the account's state is said, and why where a code says it. */
export function stateText(
  t: TFunction,
  account: AccountLike,
): { state: string; why: string | null } {
  const state = stateOf(account)
  const code = account.last_code
  const why = code && state !== 'paused_by_me' ? syncCodeText(t, code) : null
  return { state: t(`calendar.accounts.states.${state}`), why }
}

/** A subscription-like poll: every 5 s while an account that syncs is due, else when
 *  the earliest comes due (at most an hour), never while none syncs. */
const POLL_MS = 5_000
const LONGEST_WAIT_MS = 60 * 60_000

export function pollDelay(
  accounts: Pick<Schemas['AccountOut'], 'state' | 'next_sync_at'>[],
  now: number,
): number | false {
  const waits = accounts
    .filter((a) => a.state === 'active' || a.state === 'failing')
    .map((a) => Date.parse(a.next_sync_at) - now)
  if (waits.length === 0) return false
  return Math.min(Math.max(Math.min(...waits), POLL_MS), LONGEST_WAIT_MS)
}
