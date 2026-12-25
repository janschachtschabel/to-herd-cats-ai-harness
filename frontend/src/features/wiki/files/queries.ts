import { api, unwrap } from '@/lib/api'
import { pagedQuery, usePaged } from '@/lib/paging'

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
