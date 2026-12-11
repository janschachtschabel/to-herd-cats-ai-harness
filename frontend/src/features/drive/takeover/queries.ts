import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { wikiKeys } from '@/features/wiki/queries'
import { driveKeys } from '../keys'

/** Taking a file over as a page (a draft, copied now, carrying a link to its source):
 *  the linked file, or `file_id` below a linked folder. The new page emits no page
 *  event of its own (an import), so the space's pages are read again here. */
export function useTakeOver(linkId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: Schemas['DriveTakeOverIn']) =>
      unwrap(
        await api.POST('/api/drive/links/{link_id}/page', {
          params: { path: { link_id: linkId } },
          body,
        }),
      ),
    onSuccess: (made) => {
      void queryClient.invalidateQueries({ queryKey: driveKeys.links })
      void queryClient.invalidateQueries({ queryKey: wikiKeys.tree(made.page.space_id) })
    },
  })
}
