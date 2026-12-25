import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { pagedQuery, usePaged } from '@/lib/paging'

export type Connection = Schemas['ObsidianConnectionOut']
export type CreatedConnection = Schemas['ObsidianConnectionCreatedOut']

const CONNECTIONS = ['obsidian', 'connections'] as const

/** My connected vaults of every space, newest first (ended ones too, for a month). */
export function useConnections() {
  return usePaged(
    pagedQuery(CONNECTIONS, async (cursor) =>
      unwrap(
        await api.GET('/api/obsidian/connections', {
          params: { query: { cursor, limit: 100 } },
        }),
      ),
    ),
  )
}

/** A key for one space. The answer holds it this once, so it stays in no cache
 *  (`gcTime: 0`, as for access tokens). */
export function useConnect() {
  const queryClient = useQueryClient()
  return useMutation({
    gcTime: 0,
    mutationFn: async (body: Schemas['ObsidianConnectionIn']) =>
      unwrap(await api.POST('/api/obsidian/connections', { body })),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: CONNECTIONS }),
  })
}

/** Ends one of my keys for good (idempotent). */
export function useEndConnection() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) =>
      unwrap(
        await api.DELETE('/api/obsidian/connections/{connection_id}', {
          params: { path: { connection_id: id } },
        }),
      ),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: CONNECTIONS }),
  })
}
