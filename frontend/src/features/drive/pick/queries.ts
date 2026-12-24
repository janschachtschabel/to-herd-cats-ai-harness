import { useInfiniteQuery } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { googleKeys } from '../keys'
import { retryDrive } from '../queries'

type Listing = Schemas['DriveListingOut']

/** A listing at Google: each page asked only when shown or loaded on, counted, kept
 *  while the browser is open and never asked again on its own. */
function useListing(
  queryKey: readonly unknown[],
  fetchPage: (cursor: string | undefined) => Promise<Listing>,
  enabled: boolean,
) {
  const query = useInfiniteQuery({
    queryKey,
    queryFn: ({ pageParam }) => fetchPage(pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (last: Listing) => last.next_cursor ?? undefined,
    enabled,
    retry: retryDrive,
    staleTime: Infinity,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  })
  const pages = query.data?.pages ?? []
  return {
    items: pages.flatMap((p) => p.items),
    truncated: pages.some((p) => p.truncated),
    isPending: query.isPending && enabled,
    isError: query.isError && !query.isFetchNextPageError,
    error: query.error,
    /** A further page failed: what is listed stays, `loadMore` asks for it again. */
    moreError: query.isFetchNextPageError ? query.error : null,
    refetch: query.refetch,
    hasMore: query.hasNextPage,
    loadingMore: query.isFetchingNextPage,
    loadMore: () => void query.fetchNextPage(),
  }
}

/** What lies in a linked folder, `path` (at most five folder ids) down from it; each
 *  step is checked at Google against its parents. */
export function useFolderChildren(linkId: string, path: readonly string[], enabled = true) {
  return useListing(
    googleKeys.children(linkId, path),
    async (cursor) =>
      unwrap(
        await api.GET('/api/drive/links/{link_id}/children', {
          params: {
            path: { link_id: linkId },
            query: { cursor, limit: 50, ...(path.length ? { path: [...path] } : {}) },
          },
        }),
      ),
    enabled,
  )
}

/** A whole connection browsed (its root, a folder) or searched by name (`q`), only for
 *  who manages it: her own, or a space's with `drive.moderate`. */
export function useAccountBrowse(
  accountId: string,
  folder: string | null,
  q: string | null,
  enabled = true,
) {
  return useListing(
    googleKeys.browse(accountId, folder, q),
    async (cursor) =>
      unwrap(
        await api.GET('/api/drive/accounts/{account_id}/browse', {
          params: {
            path: { account_id: accountId },
            query: {
              cursor,
              limit: 50,
              ...(folder ? { folder } : {}),
              ...(q ? { q } : {}),
            },
          },
        }),
      ),
    enabled,
  )
}
