import { useQuery } from '@tanstack/react-query'
import { hasPermission, useMe } from '@/features/auth/queries'
import { api, unwrap } from '@/lib/api'
import { pagedQuery, usePaged } from '@/lib/paging'

export const peopleKeys = {
  all: ['people'] as const,
  list: (q: string) => ['people', 'list', q] as const,
  person: (id: string) => ['people', 'person', id] as const,
}

/** Whether the person may see the others (`directory.read`: everyone but guests). */
export function useSeesPeople(): boolean {
  return hasPermission(useMe(), 'directory.read')
}

/** The team by name; `q`: part of a name or a position. */
export function usePeople(q: string) {
  return usePaged(
    pagedQuery(peopleKeys.list(q), async (cursor) =>
      unwrap(await api.GET('/api/people', { params: { query: { cursor, q } } })),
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
