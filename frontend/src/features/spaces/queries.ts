import {
  type QueryClient,
  queryOptions,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'
import { teamKeys } from '@/features/teams/queries'
import { wikiKeys } from '@/features/wiki/queries'
import { api, unwrap, type Schemas, type SpaceMember } from '@/lib/api'
import { pagedQuery, usePaged } from '@/lib/paging'

export const spacesQuery = pagedQuery(['spaces', 'list'], async (cursor) =>
  unwrap(await api.GET('/api/spaces', { params: { query: { cursor } } })),
)

/** The spaces of one team that the person may see. */
const teamSpacesQuery = (teamId: string) =>
  pagedQuery([...spacesQuery.queryKey, 'team', teamId], async (cursor) =>
    unwrap(await api.GET('/api/spaces', { params: { query: { cursor, team_id: teamId } } })),
  )

/** The sidebar's list: like `spacesQuery`, without other people's personal spaces
 *  (the server leaves them out before paging, so no page is filled with them). */
export const sidebarSpacesQuery = pagedQuery(['spaces', 'sidebar'], async (cursor) =>
  unwrap(
    await api.GET('/api/spaces', {
      params: { query: { cursor, include_others_personal: false } },
    }),
  ),
)

export const spaceQuery = (spaceId: string) =>
  queryOptions({
    queryKey: ['spaces', 'detail', spaceId],
    queryFn: async () =>
      unwrap(await api.GET('/api/spaces/{space_id}', { params: { path: { space_id: spaceId } } })),
  })

export const spaceMembersQuery = (spaceId: string) =>
  pagedQuery(['spaces', 'members', spaceId], async (cursor) =>
    unwrap(
      await api.GET('/api/spaces/{space_id}/members', {
        params: { path: { space_id: spaceId }, query: { cursor } },
      }),
    ),
  )

/** Both lists (spaces page, sidebar) after a space was created or changed. */
function invalidateSpaceLists(queryClient: QueryClient) {
  return Promise.all([
    queryClient.invalidateQueries({ queryKey: spacesQuery.queryKey }),
    queryClient.invalidateQueries({ queryKey: sidebarSpacesQuery.queryKey }),
  ])
}

/** Reads the lists of spaces again, for who edits a space from its row in one. */
export function useReloadSpaceLists() {
  const queryClient = useQueryClient()
  return () => invalidateSpaceLists(queryClient)
}

export function useSpaces() {
  return usePaged(spacesQuery)
}

export function useTeamSpaces(teamId: string) {
  return usePaged(teamSpacesQuery(teamId))
}

export function useSidebarSpaces() {
  return usePaged(sidebarSpacesQuery)
}

export function useSpace(spaceId: string) {
  return useQuery(spaceQuery(spaceId))
}

export function useSpaceMembers(spaceId: string) {
  return usePaged(spaceMembersQuery(spaceId))
}

export function useCreateSpace() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: Schemas['SpaceCreate']) =>
      unwrap(await api.POST('/api/spaces', { body })),
    onSuccess: (space) => {
      queryClient.setQueryData(spaceQuery(space.id).queryKey, space)
      void invalidateSpaceLists(queryClient)
    },
    // The team chosen may be gone: the choice shows who is left.
    onError: () => queryClient.invalidateQueries({ queryKey: teamKeys.all }),
  })
}

export function useUpdateSpace(spaceId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: Schemas['SpaceUpdateIn']) =>
      unwrap(
        await api.PATCH('/api/spaces/{space_id}', {
          params: { path: { space_id: spaceId } },
          body,
        }),
      ),
    onSuccess: (space) => {
      const before = queryClient.getQueryData(spaceQuery(spaceId).queryKey)
      queryClient.setQueryData(spaceQuery(spaceId).queryKey, space)
      void invalidateSpaceLists(queryClient)
      // A team it was given to is a member from then on.
      if (before?.team?.id !== space.team?.id) {
        void queryClient.invalidateQueries({ queryKey: spaceMembersQuery(spaceId).queryKey })
      }
      // Which pages are due for review follows the interval.
      if (before?.review_interval_days !== space.review_interval_days) {
        void queryClient.invalidateQueries({ queryKey: wikiKeys.all })
      }
    },
    onError: () => queryClient.invalidateQueries({ queryKey: teamKeys.all }),
  })
}

export function useSetSpaceMember(spaceId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: Schemas['SpaceMemberIn']) =>
      unwrap(
        await api.PUT('/api/spaces/{space_id}/members', {
          params: { path: { space_id: spaceId } },
          body,
        }),
      ),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: spaceMembersQuery(spaceId).queryKey }),
  })
}

export function useRemoveSpaceMember(spaceId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (member: SpaceMember) =>
      unwrap(
        await api.DELETE('/api/spaces/{space_id}/members/{member_type}/{member_id}', {
          params: {
            path: {
              space_id: spaceId,
              member_type: member.member_type as 'user' | 'group',
              member_id: member.member_id,
            },
          },
        }),
      ),
    onSuccess: (_, member) => {
      // The space's team that leaves it no longer holds it.
      if (member.member_type === 'group') {
        void queryClient.invalidateQueries({ queryKey: spaceQuery(spaceId).queryKey })
        void invalidateSpaceLists(queryClient)
      }
      return queryClient.invalidateQueries({ queryKey: spaceMembersQuery(spaceId).queryKey })
    },
  })
}
