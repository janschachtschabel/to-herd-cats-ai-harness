import { useInfiniteQuery } from '@tanstack/react-query'
import { api, unwrap, type MessageHit, type SearchHit, type TicketHit } from '@/lib/api'

const PAGE_SIZE = 20

export type AnyHit = SearchHit | MessageHit | TicketHit

function shown(hit: { type: string }): hit is AnyHit {
  return hit.type !== 'file'
}

/** Full-text search over the pages, messages and tickets one may read (the server
 *  filters by rights, one ranking for all; a ticket's key ranks it first); nothing is
 *  asked while `q` is blank. */
export function useSearch(q: string, spaceId: string | null) {
  const query = useInfiniteQuery({
    queryKey: ['search', q, spaceId],
    queryFn: async ({ pageParam }) =>
      unwrap(
        await api.GET('/api/search', {
          params: {
            query: {
              q,
              space_id: spaceId ?? undefined,
              types: 'page,message,ticket',
              cursor: pageParam,
              limit: PAGE_SIZE,
            },
          },
        }),
      ),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (last) => last.next_cursor ?? undefined,
    enabled: q.trim() !== '',
  })
  // Files are not asked for (`types`); the filter only narrows the type until M5 rest
  // Task 6 gives file hits a row of their own (review M5 RA5-7).
  const items: AnyHit[] = query.data?.pages.flatMap((page) => page.items.filter(shown)) ?? []
  return {
    items,
    isFetching: query.isFetching,
    isError: query.isError,
    error: query.error,
    hasMore: query.hasNextPage,
    loadMore: () => void query.fetchNextPage(),
  }
}
