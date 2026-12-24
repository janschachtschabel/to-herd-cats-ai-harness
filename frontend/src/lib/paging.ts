import {
  infiniteQueryOptions,
  useInfiniteQuery,
  type QueryKey,
  type UseInfiniteQueryResult,
} from '@tanstack/react-query'
import type { Page } from './api'

/** Query options for a cursor-paged list endpoint ("Mehr laden"). */
export function pagedQuery<T>(
  queryKey: QueryKey,
  fetchPage: (cursor: string | undefined) => Promise<Page<T>>,
) {
  return infiniteQueryOptions({
    queryKey,
    queryFn: ({ pageParam }) => fetchPage(pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (last: Page<T>) => last.next_cursor ?? undefined,
  })
}

/** The errors a further page failed with. A list read again after one keeps its error
 *  until the answer is there, while the query no longer says which page it was. */
const further = new WeakSet<object>()

/** What failed, the one way for every paged list: a further page's failure is not the
 *  list's (`isError`, `error`), whose items still hold; it is `moreError`, said below
 *  the list, and `loadMore` asks for that page alone again. */
export function pageFailure(
  query: Pick<UseInfiniteQueryResult, 'isError' | 'error' | 'isFetchNextPageError'>,
) {
  if (query.isFetchNextPageError && query.error) further.add(query.error)
  const more = query.error !== null && further.has(query.error)
  return {
    isError: query.isError && !more,
    error: more ? null : query.error,
    moreError: more ? query.error : null,
  }
}

/** A paged list with its loaded items flattened. */
export function usePaged<T>(options: ReturnType<typeof pagedQuery<T>>) {
  const query = useInfiniteQuery(options)
  const items: T[] = query.data?.pages.flatMap((page) => page.items) ?? []
  return {
    items,
    isPending: query.isPending,
    ...pageFailure(query),
    refetch: query.refetch,
    hasMore: query.hasNextPage,
    loadingMore: query.isFetchingNextPage,
    loadMore: () => void query.fetchNextPage(),
  }
}
