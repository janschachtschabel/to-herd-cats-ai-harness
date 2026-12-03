import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { pagedQuery } from '@/lib/paging'
import { calendarKeys } from '../keys'
import { useLoaded } from '../queries'

export type Conflict = Schemas['ConflictOut']

const conflictsQuery = pagedQuery(calendarKeys.conflicts, async (cursor) =>
  unwrap(await api.GET('/api/calendar/conflicts', { params: { query: { cursor, limit: 50 } } })),
)

/** The local versions kept for me, newest first (30 days), read-only; the next page
 *  on request. */
export function useConflicts() {
  return useLoaded(conflictsQuery, { everything: false })
}

/** „Erledigt“: the kept version goes; nothing is written back. */
export function useDismissConflict() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) =>
      unwrap(
        await api.DELETE('/api/calendar/conflicts/{conflict_id}', {
          params: { path: { conflict_id: id } },
        }),
      ),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: calendarKeys.conflicts }),
  })
}
