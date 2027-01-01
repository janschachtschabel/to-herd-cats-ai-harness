import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, unwrap } from '@/lib/api'

/** What is watched: nothing, the page alone, or it with everything below. */
export type Watched = 'off' | 'page' | 'branch'

const watchKey = (pageId: string) => ['page-watch', pageId] as const

/** Whether one watches the page oneself. Refused (404) to an admin who is no member of the
 *  space: she is told of nothing there. */
export function usePageWatch(pageId: string) {
  return useQuery({
    queryKey: watchKey(pageId),
    queryFn: async () =>
      unwrap(
        await api.GET('/api/pages/{page_id}/watch', { params: { path: { page_id: pageId } } }),
      ),
    retry: false,
  })
}

export function useSetPageWatch(pageId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (watched: Watched) => {
      const params = { params: { path: { page_id: pageId } } }
      if (watched === 'off') return unwrap(await api.DELETE('/api/pages/{page_id}/watch', params))
      return unwrap(
        await api.PUT('/api/pages/{page_id}/watch', {
          ...params,
          body: { with_children: watched === 'branch' },
        }),
      )
    },
    // The pages below are told of from here too.
    onSettled: () => queryClient.invalidateQueries({ queryKey: ['page-watch'] }),
  })
}
