import { useMutation, useQueryClient, type QueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { pagedQuery, usePaged } from '@/lib/paging'
import { uploadAttachment } from '../attachments/queries'
import { invalidateTree } from '../queries'

type LoosePage = Schemas['FilesPageOut']

export const filesKey = ['wiki', 'files'] as const

/** The files of a space one sees, newest first; `q`: part of a file's name. */
export function useSpaceFiles(spaceId: string, q: string) {
  return usePaged(
    pagedQuery([...filesKey, spaceId, q], async (cursor) =>
      unwrap(
        await api.GET('/api/spaces/{space_id}/files', {
          params: { path: { space_id: spaceId }, query: { cursor, q } },
        }),
      ),
    ),
  )
}

/** Puts files into the space, one after the other, on the page chosen, else on its
 *  page for loose files (made now if there is none). One that is refused stops none of the others; each refused
 *  one is told with its reason. */
export function useDropFiles(spaceId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ files, chosen }: { files: readonly File[]; chosen?: LoosePage }) => {
      const page =
        chosen ??
        unwrap(
          await api.POST('/api/spaces/{space_id}/files/page', {
            params: { path: { space_id: spaceId } },
          }),
        )
      const refused: { name: string; error: unknown }[] = []
      for (const file of files)
        await uploadAttachment(page.page_id, file).catch((error: unknown) =>
          refused.push({ name: file.name, error }),
        )
      return { page, count: files.length - refused.length, refused }
    },
    onSettled: () => stored(queryClient, spaceId),
  })
}

async function stored(queryClient: QueryClient, spaceId: string) {
  void queryClient.invalidateQueries({ queryKey: ['wiki', 'attachments'] })
  await Promise.all([
    queryClient.invalidateQueries({ queryKey: filesKey }),
    invalidateTree(queryClient, spaceId),
  ])
}
