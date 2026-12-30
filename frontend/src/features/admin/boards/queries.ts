import { queryOptions, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { meQuery } from '@/features/auth/queries'
import { api, unwrap, type Schemas } from '@/lib/api'

export type BoardSettings = Schemas['BoardSettingsOut']

export const boardSettingsQuery = queryOptions({
  queryKey: ['admin', 'board-settings'],
  queryFn: async (): Promise<BoardSettings> => unwrap(await api.GET('/api/admin/board-settings')),
})

export function useBoardSettings() {
  return useQuery(boardSettingsQuery)
}

/** Switches whiteboards on or off for everyone at the version read; `board.use` follows,
 *  so `/auth/me` is read again. */
export function useSaveBoardSettings() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: Schemas['BoardSettingsIn']) =>
      unwrap(await api.PUT('/api/admin/board-settings', { body })),
    onSuccess: (saved) => {
      queryClient.setQueryData(boardSettingsQuery.queryKey, saved)
      void queryClient.invalidateQueries({ queryKey: meQuery.queryKey })
    },
  })
}
