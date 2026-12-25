import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type WikiPage } from '@/lib/api'
import { refetchOnConflict, storePage } from '../queries'

/** The page's further properties, at the version they were read at. */
export function useSetProperties(page: WikiPage) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: { properties: string; version: number }) =>
      unwrap(
        await api.PUT('/api/pages/{page_id}/properties', {
          params: { path: { page_id: page.id } },
          body,
        }),
      ),
    onSuccess: (updated) => storePage(queryClient, updated),
    onError: (error) => refetchOnConflict(queryClient, page, error),
  })
}
