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

/** The confirmed origins with the hosts she confirmed besides: the server's first, each
 *  once, at most `MAX_ORIGINS`. */
export function withHosts(origins: readonly string[], hosts: readonly string[]): string[] {
  return [...new Set([...origins, ...hosts])].slice(0, MAX_ORIGINS)
}

/** Whether the server cannot be synced with at all (no `sync-collection`). */
export function noSyncCollection(error: unknown): boolean {
  return error instanceof ApiError && error.code === 'calendar_sync.caldav_no_sync_collection'
}
