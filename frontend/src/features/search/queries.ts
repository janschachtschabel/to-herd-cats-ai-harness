import { useInfiniteQuery } from '@tanstack/react-query'
import {
  api,
  unwrap,
  type FileHit,
  type MessageHit,
  type SearchHit,
  type TicketHit,
} from '@/lib/api'

const PAGE_SIZE = 20

export type AnyHit = SearchHit | MessageHit | TicketHit | FileHit

const ALL_TYPES = 'page,message,ticket,file'

/** Full-text search over the pages, converted files, messages and tickets one may read
 *  (the server filters by rights, one ranking for all; a ticket's key ranks it first);
 *  `onlyFiles` asks for files alone; nothing is asked while `q` is blank. */
export function useSearch(q: string, spaceId: string | null, onlyFiles = false) {
  const types = onlyFiles ? 'file' : ALL_TYPES
  const query = useInfiniteQuery({
    queryKey: ['search', q, spaceId, types],
    queryFn: async ({ pageParam }) =>
      unwrap(
        await api.GET('/api/search', {
          params: {
            query: {
              q,
              space_id: spaceId ?? undefined,
              types,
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
  const items: AnyHit[] = query.data?.pages.flatMap((page) => page.items) ?? []
  return {
    items,
    isFetching: query.isFetching,
    isError: query.isError,
    error: query.error,
    hasMore: query.hasNextPage,
    loadMore: () => void query.fetchNextPage(),
  }
}
