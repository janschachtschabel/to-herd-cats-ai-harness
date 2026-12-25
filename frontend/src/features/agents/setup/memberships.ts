import { useMutation, useQueryClient } from '@tanstack/react-query'
import { spaceMembersQuery } from '@/features/spaces/queries'
import { api, unwrap, type SpaceRole } from '@/lib/api'
import { agentKeys } from '../keys'

/** Takes an agent into a space, changes its role there or takes it out (`role` null):
 *  the space's own members routes, so the right is the space's (its admins). What the
 *  agent reaches (its spaces, whether a skill is usable) is read again. */
export function useSetMembership(agentId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ spaceId, role }: { spaceId: string; role: SpaceRole | null }) => {
      if (role === null) {
        return unwrap(
          await api.DELETE('/api/spaces/{space_id}/members/{member_type}/{member_id}', {
            params: { path: { space_id: spaceId, member_type: 'agent', member_id: agentId } },
          }),
        )
      }
      return unwrap(
        await api.PUT('/api/spaces/{space_id}/members', {
          params: { path: { space_id: spaceId } },
          body: { member_type: 'agent', member_id: agentId, role },
        }),
      )
    },
    onSettled: (_data, _error, { spaceId }) => {
      void queryClient.invalidateQueries({ queryKey: spaceMembersQuery(spaceId).queryKey })
      return queryClient.invalidateQueries({ queryKey: agentKeys.detail(agentId) })
    },
  })
}
