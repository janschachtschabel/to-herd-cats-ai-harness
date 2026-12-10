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

/** Asking Google: never refreshed on its own (see above). */
export const googleKeys = {
  details: (linkId: string) => ['drive-google', 'details', linkId] as const,
  children: (linkId: string, path: readonly string[]) =>
    ['drive-google', 'children', linkId, ...path] as const,
  browse: (accountId: string, folder: string | null, q: string | null) =>
    ['drive-google', 'browse', accountId, folder, q] as const,
  search: (q: string) => ['drive-google', 'search', q] as const,
}
