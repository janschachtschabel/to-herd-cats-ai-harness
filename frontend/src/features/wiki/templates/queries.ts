import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type WikiPage } from '@/lib/api'
import { invalidateTree, refetchOnConflict, storePage } from '../queries'

/** Offers the page as a template for new pages of its space, or no longer. */
export function useMarkTemplate(page: WikiPage) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (isTemplate: boolean) =>
      unwrap(
        await api.PUT('/api/pages/{page_id}/template', {
          params: { path: { page_id: page.id } },
          body: { is_template: isTemplate, version: page.version },
        }),
      ),
    onSuccess: (marked) => {
      storePage(queryClient, marked)
      void invalidateTree(queryClient, page.space_id)
    },
    onError: (error) => refetchOnConflict(queryClient, page, error),
  })
}
