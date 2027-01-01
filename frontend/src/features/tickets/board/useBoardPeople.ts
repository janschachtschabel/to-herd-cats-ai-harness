import { useQuery } from '@tanstack/react-query'
import { useMemo } from 'react'
import { usePermission } from '@/features/auth/queries'
import { api, unwrap, type Board, type DirectoryEntry } from '@/lib/api'

/** So many pages of 100 are read: a select beyond that helps nobody. */
const PAGES = 3

/** Whom the board can be narrowed to: who may read the space (with `directory.read`), and
 *  whoever a card shown names. */
export function useBoardPeople(spaceId: string, board: Board | undefined): DirectoryEntry[] {
  const enabled = usePermission('directory.read')
  const directory = useQuery({
    queryKey: ['directory', 'board', spaceId],
    queryFn: async () => {
      const found: DirectoryEntry[] = []
      let cursor: string | undefined
      for (let page = 0; page < PAGES; page += 1) {
        const answer = unwrap(
          await api.GET('/api/directory', {
            params: { query: { space_id: spaceId, limit: 100, cursor } },
          }),
        )
        found.push(...answer.items)
        cursor = answer.next_cursor ?? undefined
        if (!cursor) break
      }
      return found
    },
    enabled,
    staleTime: 5 * 60_000,
  })
  return useMemo(() => {
    const people = new Map<string, DirectoryEntry>()
    for (const entry of directory.data ?? []) people.set(entry.id, entry)
    for (const column of board?.columns ?? []) {
      for (const { assignee } of column.items) {
        if (!assignee?.name || people.has(assignee.id) || assignee.type === 'system') continue
        people.set(assignee.id, { type: assignee.type, id: assignee.id, name: assignee.name })
      }
    }
    return [...people.values()].sort((a, b) => a.name.localeCompare(b.name))
  }, [directory.data, board])
}
