import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { attachmentsQuery } from '@/features/wiki/attachments/queries'

/** Copying a file as an attachment of a page (as it is now, no link back to Drive):
 *  the linked file, or `file_id` below a linked folder. The page's file list is read
 *  again; from then on the copy is a file of the page like any other. */
export function useCopyFile(linkId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: Schemas['DriveCopyIn']) =>
      unwrap(
        await api.POST('/api/drive/links/{link_id}/attachment', {
          params: { path: { link_id: linkId } },
          body,
        }),
      ),
    onSuccess: (made) =>
      void queryClient.invalidateQueries({ queryKey: attachmentsQuery(made.page_id).queryKey }),
  })
}
