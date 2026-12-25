import { useQuery } from '@tanstack/react-query'
import { hasPermission, useMe } from '@/features/auth/queries'
import { api, unwrap } from '@/lib/api'
import { pagedQuery, usePaged } from '@/lib/paging'

export const peopleKeys = {
  all: ['people'] as const,
  list: (q: string, teamId: string | null) => ['people', 'list', q, teamId] as const,
  person: (id: string) => ['people', 'person', id] as const,
}

/** Whether the person may see the others (`directory.read`: everyone but guests). */
export function useSeesPeople(): boolean {
  return hasPermission(useMe(), 'directory.read')
}

/** Everybody by name; `q`: part of a name or a position, `teamId`: only that team's. */
export function usePeople(q: string, teamId: string | null = null) {
  return usePaged(
    pagedQuery(peopleKeys.list(q, teamId), async (cursor) =>
      unwrap(await api.GET('/api/people', { params: { query: { cursor, q, team_id: teamId } } })),
    ),
  )
}

export function usePerson(id: string) {
  return useQuery({
    queryKey: peopleKeys.person(id),
    queryFn: async () =>
      unwrap(await api.GET('/api/people/{person_id}', { params: { path: { person_id: id } } })),
  })
}
