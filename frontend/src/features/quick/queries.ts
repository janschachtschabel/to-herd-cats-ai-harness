import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useMe } from '@/features/auth/queries'
import { api, unwrap, type Schemas } from '@/lib/api'
import { recentElsewhere, type Opened } from './recent'

export type QuickTarget = Schemas['QuickTargetOut']

export const quickKeys = {
  all: ['quick'] as const,
  favorites: ['quick', 'favorites'] as const,
  named: (ids: string[]) => ['quick', 'named', ids] as const,
}

/** A person keeps at most this many, so one answer holds them all. */
const ALL = 100

/** What she keeps, the newest first. `fresh`: names and rights are read again, as a menu
 *  shows them; the star of a page is content with what is known. */
export function useFavorites({ fresh = false }: { fresh?: boolean } = {}) {
  return useQuery({
    queryKey: quickKeys.favorites,
    queryFn: async () =>
      unwrap(await api.GET('/api/favorites', { params: { query: { limit: ALL } } })).items,
    staleTime: fresh ? 0 : Infinity,
  })
}

export function useKeepFavorite({ kind, id }: Opened) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (keep: boolean) => {
      const params = { params: { path: { kind, target_id: id } } }
      if (keep) return unwrap(await api.PUT('/api/favorites/{kind}/{target_id}', params))
      return unwrap(await api.DELETE('/api/favorites/{kind}/{target_id}', params))
    },
    // Awaited: the star turns with what is stored.
    onSettled: () => queryClient.invalidateQueries({ queryKey: quickKeys.favorites }),
  })
}

/** What she opened last in this browser, named by the server, which leaves out what she
 *  may not read (any more). The list is the one of when the view opened. */
export function useRecent() {
  const personId = useMe()?.user.id
  const [opened] = useState(() => (personId ? recentElsewhere(personId) : []))
  const idsOf = (kind: Opened['kind']) => opened.filter((o) => o.kind === kind).map((o) => o.id)
  const query = useQuery({
    queryKey: quickKeys.named(opened.map((one) => one.id)),
    queryFn: async () =>
      unwrap(
        await api.GET('/api/quick-access', {
          params: { query: { page: idsOf('page'), ticket: idsOf('ticket') } },
        }),
      ),
    enabled: opened.length > 0,
  })
  const named = new Map(query.data?.map((target) => [target.id, target]))
  return {
    items: opened.flatMap((one) => named.get(one.id) ?? []),
    isPending: query.isLoading,
    error: query.error,
  }
}
