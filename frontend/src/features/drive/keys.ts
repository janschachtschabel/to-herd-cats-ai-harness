import type { DriveTarget } from './target'

/** The query keys of Drive (plan M11 task 7). Keys under `drive` read only what the
 *  system stores (connections, links, apps): a `resync` or a `drive.changed` refreshes
 *  them freely. What asks Google (a link's details, a folder's or an account's listing,
 *  the search) counts against 60 asks a person in 10 minutes, so those keys lie
 *  outside `drive` and nothing refreshes them on its own (as the calendar's
 *  `remoteKey`). */
export const driveKeys = {
  all: ['drive'] as const,
  /** Mine and those of the spaces I belong to (`GET /api/drive/accounts`). */
  accounts: ['drive', 'accounts'] as const,
  /** One space's connection (`GET /api/spaces/{id}/drive-account`). */
  spaceAccounts: ['drive', 'space-account'] as const,
  spaceAccount: (spaceId: string) => ['drive', 'space-account', spaceId] as const,
  /** The Drive apps one connects through (`GET /api/drive/apps`). */
  apps: ['drive', 'apps'] as const,
  /** The links of a page, a ticket or a space. */
  links: ['drive', 'links'] as const,
  targetLinks: (target: DriveTarget) => ['drive', 'links', target.kind, target.key] as const,
}

/** The first part of every key that asks Google: `access.changed` leaves them alone
 *  (`features/messaging/live.ts`), review R7-1. */
export const GOOGLE_ROOT = 'drive-google'

/** Asking Google: never refreshed on its own (see above): no live event, no `resync`,
 *  no `access.changed`, no reconnect, no retry of an answer (a 502 is Google's). */
export const googleKeys = {
  details: (linkId: string) => [GOOGLE_ROOT, 'details', linkId] as const,
  children: (linkId: string, path: readonly string[]) =>
    [GOOGLE_ROOT, 'children', linkId, ...path] as const,
  browse: (accountId: string, folder: string | null, q: string | null) =>
    [GOOGLE_ROOT, 'browse', accountId, folder, q] as const,
  search: (q: string) => [GOOGLE_ROOT, 'search', q] as const,
}
