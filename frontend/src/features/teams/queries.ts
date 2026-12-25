import { useMutation, useQueryClient, type QueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { pagedQuery, usePaged } from '@/lib/paging'

export const teamKeys = { all: ['teams'] as const }

const teamsQuery = pagedQuery([...teamKeys.all, 'list'], async (cursor) =>
  unwrap(await api.GET('/api/teams', { params: { query: { cursor, limit: 100 } } })),
)

/** The teams by name, to choose from (`directory.read`). */
export function useTeams() {
  return usePaged(teamsQuery)
}

/** What names a team or follows from one, after a group or its people changed: the choice
 *  of teams, the spaces (their team, who is a member) and the people's teams. A deleted
 *  group's own queries are not asked again while its page still stands. */
export function invalidateTeams(queryClient: QueryClient, deleted?: string) {
  for (const queryKey of [teamKeys.all, ['admin', 'groups'], ['spaces'], ['people']]) {
    void queryClient.invalidateQueries({
      queryKey,
      predicate: (query) => deleted === undefined || !query.queryKey.includes(deleted),
    })
  }
}

/** A team with its people and its space, in one step. */
export function useCreateTeam() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: Schemas['TeamCreate']) =>
      unwrap(await api.POST('/api/teams', { body })),
    // A refusal may mean that the space or a person offered is out of date.
    onSettled: () => invalidateTeams(queryClient),
  })
}
