import { ApiError } from '@/lib/api'

/** An account holds at most three origins (`AccountCreate.origins`). */
export const MAX_ORIGINS = 3

/** The address as typed, ready for discovery: trimmed, `https://` put in front of a
 *  bare host („cloud.example.com“), any other scheme left for the server to judge. */
export function addressOf(typed: string): string {
  const address = typed.trim()
  if (address === '' || /^[a-z][a-z0-9+.-]*:\/\//i.test(address)) return address
  return `https://${address}`
}

/** The second hosts a 409 `calendar_sync.caldav_other_host` names (`details.hosts`),
 *  or null for any other answer. */
export function otherHosts(error: unknown): string[] | null {
  if (!(error instanceof ApiError) || error.code !== 'calendar_sync.caldav_other_host') return null
  const hosts = error.details?.hosts
  return Array.isArray(hosts) ? hosts.filter((h): h is string => typeof h === 'string') : []
}

/** The confirmed origins with the hosts she confirmed besides, each once; null when
 *  they do not fit one account (`MAX_ORIGINS`): then no confirm is offered, as sending
 *  fewer would be refused for the same host again (R17-4). */
export function withHosts(origins: readonly string[], hosts: readonly string[]): string[] | null {
  const all = [...new Set([...origins, ...hosts])]
  return all.length > MAX_ORIGINS ? null : all
}

/** Whether the server cannot be synced with at all (no `sync-collection`). */
export function noSyncCollection(error: unknown): boolean {
  return error instanceof ApiError && error.code === 'calendar_sync.caldav_no_sync_collection'
}
