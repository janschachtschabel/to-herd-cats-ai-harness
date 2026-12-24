import { useInfiniteQuery } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { googleKeys } from '../keys'
import { retryDrive } from '../queries'

export type DriveHit = Schemas['DriveHitOut']
type Found = Schemas['DriveSearchOut']

/** Google searched below the linked folders one may read (each through the connection
 *  that serves it); asked only for a text the person sent (`q` non-empty), counted,
 *  never asked again on its own. `truncated`: not every folder was searched. */
export function useDriveSearch(q: string) {
  const query = useInfiniteQuery({
    queryKey: googleKeys.search(q),
    queryFn: async ({ pageParam }): Promise<Found> =>
      unwrap(
        await api.GET('/api/drive/search', {
          params: { query: { q, cursor: pageParam, limit: 25 } },
        }),
      ),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (last: Found) => last.next_cursor ?? undefined,
    enabled: q !== '',
    retry: retryDrive,
    staleTime: Infinity,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  })
  const pages = query.data?.pages ?? []
  return {
    items: pages.flatMap((p) => p.items),
    truncated: pages.some((p) => p.truncated),
    isPending: query.isPending && q !== '',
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
