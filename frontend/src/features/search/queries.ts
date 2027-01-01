import type { QuickTarget } from '@/features/quick/queries'
import { useInfiniteQuery, useQueryClient } from '@tanstack/react-query'
import {
  api,
  ApiError,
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
 *  `onlyFiles` asks for files alone; nothing is asked while `q` is blank. `expired`: the
 *  list cannot go on (409 `search.list_expired`), only `restart` finds more. */
export function useSearch(q: string, spaceId: string | null, onlyFiles = false) {
  const types = onlyFiles ? 'file' : ALL_TYPES
  const client = useQueryClient()
  const queryKey = ['search', q, spaceId, types]
  const query = useInfiniteQuery({
    queryKey,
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
    retry: (failures, error) => !(error instanceof ApiError) && failures < 1,
  })
  const items: AnyHit[] = query.data?.pages.flatMap((page) => page.items) ?? []
  return {
    items,
    isFetching: query.isFetching,
    isError: query.isError,
    error: query.error,
    expired: query.error instanceof ApiError && query.error.code === 'search.list_expired',
    hasMore: query.hasNextPage,
    loadMore: () => void query.fetchNextPage(),
    restart: () => void client.resetQueries({ queryKey, exact: true }),
  }
}

/** What the palette offers: a hit, or a page or ticket opened before. */
export type PaletteItem = AnyHit | QuickTarget

export const isHit = (item: PaletteItem): item is AnyHit => 'type' in item
