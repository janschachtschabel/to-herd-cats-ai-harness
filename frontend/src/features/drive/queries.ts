import { queryOptions, useQuery } from '@tanstack/react-query'
import { api, ApiError, unwrap, type Page, type Schemas } from '@/lib/api'
import { pagedQuery, usePaged } from '@/lib/paging'
import { driveKeys, googleKeys } from './keys'
import type { DriveTarget } from './target'

export type DriveAccount = Schemas['DriveAccountOut']
export type DriveLink = Schemas['DriveLinkOut']
export type DriveApp = Schemas['DriveAppOut']
export type DriveItem = Schemas['DriveItemOut']
export type LinkDetails = Schemas['DriveLinkDetailsOut']

/** Every answer of the API is an answer, never asked again on its own: a refusal, and a
 *  5xx too (a 502 is Google's answer; what asks Google counts against the person's 60
 *  asks in 10 minutes, 429 `drive.limited`). Only a request that got no answer is
 *  tried once more. */
export function retryDrive(failures: number, error: Error): boolean {
  if (error instanceof ApiError) return false
  return failures < 1
}

/** A short list read whole, page after page. */
async function everyPage<T>(fetchPage: (cursor?: string) => Promise<Page<T>>): Promise<T[]> {
  const items: T[] = []
  let cursor: string | undefined
  do {
    const found = await fetchPage(cursor)
    items.push(...found.items)
    cursor = found.next_cursor ?? undefined
  } while (cursor)
  return items
}

export const driveAccountsQuery = queryOptions({
  queryKey: driveKeys.accounts,
  queryFn: () =>
    everyPage(async (cursor) =>
      unwrap(await api.GET('/api/drive/accounts', { params: { query: { cursor, limit: 100 } } })),
    ),
  retry: retryDrive,
})

/** My own connections and those of the spaces I belong to (never by admin power). */
export function useDriveAccounts({ enabled = true } = {}) {
  return useQuery({ ...driveAccountsQuery, enabled })
}

/** A space's connection; null when it has none (404 `drive.account_not_found`). Asked
 *  only with `drive.read` there (`enabled`). */
export function useSpaceDriveAccount(spaceId: string, { enabled = true } = {}) {
  return useQuery({
    queryKey: driveKeys.spaceAccount(spaceId),
    queryFn: async (): Promise<DriveAccount | null> => {
      const answer = await api.GET('/api/spaces/{space_id}/drive-account', {
        params: { path: { space_id: spaceId } },
      })
      if (answer.response.status === 404) return null
      return unwrap(answer)
    },
    enabled,
    retry: retryDrive,
  })
}

/** The Drive apps one connects through (`drive.connect`): id and name only. */
export function useDriveApps({ enabled = true } = {}) {
  return useQuery({
    queryKey: driveKeys.apps,
    queryFn: () =>
      everyPage(async (cursor) =>
        unwrap(await api.GET('/api/drive/apps', { params: { query: { cursor, limit: 100 } } })),
      ),
    enabled,
    retry: retryDrive,
  })
}

async function linksPage(target: DriveTarget, cursor: string | undefined) {
  const query = { cursor, limit: 50 }
  if (target.kind === 'page') {
    return unwrap(
      await api.GET('/api/pages/{page_id}/drive-links', {
        params: { path: { page_id: target.key }, query },
      }),
    )
  }
  if (target.kind === 'ticket') {
    return unwrap(
      await api.GET('/api/tickets/{number}/drive-links', {
        params: { path: { number: target.number }, query },
      }),
    )
  }
  return unwrap(
    await api.GET('/api/spaces/{space_id}/drive-links', {
      params: { path: { space_id: target.key }, query },
    }),
  )
}

/** The links of a target: what the system stores (title, kind, the link to Google, the
 *  lock), never Google asked. */
export function useDriveLinks(target: DriveTarget) {
  return usePaged(
    pagedQuery<DriveLink>(driveKeys.targetLinks(target), (cursor) => linksPage(target, cursor)),
  )
}

/** A link's details at Google: asked only once the person opens them (`enabled`),
 *  counted, never asked again on its own. `access: false` with no file is both "no
 *  connection of mine opens it" and "gone", alike. */
export function useLinkDetails(linkId: string, { enabled }: { enabled: boolean }) {
  return useQuery({
    queryKey: googleKeys.details(linkId),
    queryFn: async () =>
      unwrap(
        await api.GET('/api/drive/links/{link_id}', { params: { path: { link_id: linkId } } }),
      ),
    enabled,
    retry: retryDrive,
    staleTime: 60_000,
    refetchOnReconnect: false,
  })
}
