import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { meQuery } from '@/features/auth/queries'
import { api, unwrap, type Schemas } from '@/lib/api'
import { pagedQuery, usePaged } from '@/lib/paging'
import { aiKeys } from './keys'

type GroupAssignment = Schemas['GroupAssignmentOut']

/** The whole ordered group list; it is saved as a whole, so it is read as one. */
async function allGroups(): Promise<GroupAssignment[]> {
  const items: GroupAssignment[] = []
  let cursor: string | undefined
  do {
    const page = unwrap(
      await api.GET('/api/ai/assignments/groups', { params: { query: { cursor, limit: 100 } } }),
    )
    items.push(...page.items)
    cursor = page.next_cursor ?? undefined
  } while (cursor)
  return items
}

/** Who uses which model (`ai.manage`): the standard and the ordered group list with the
 *  version they share. One read, the version before the groups: a version never stands
 *  for groups older than itself (audit 9, AU9-1). */
export function useAssignments() {
  return useQuery({
    queryKey: aiKeys.assignments,
    queryFn: async () => {
      const overview = unwrap(await api.GET('/api/ai/assignments'))
      return { overview, groups: await allGroups() }
    },
  })
}

export type Assignments = NonNullable<ReturnType<typeof useAssignments>['data']>

export const userAssignmentsQuery = pagedQuery(aiKeys.userAssignments, async (cursor) =>
  unwrap(await api.GET('/api/ai/assignments/users', { params: { query: { cursor } } })),
)

export function useUserAssignments() {
  return usePaged(userAssignmentsQuery)
}

/** After any change: the lists, and my own `ai.use` (I may have gained or lost it). */
function useRefresh() {
  const queryClient = useQueryClient()
  return () => {
    void queryClient.invalidateQueries({ queryKey: aiKeys.assignments })
    void queryClient.invalidateQueries({ queryKey: meQuery.queryKey })
  }
}

export function useSetDefault() {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: async (body: Schemas['DefaultIn']) =>
      unwrap(await api.PUT('/api/ai/assignments/default', { body })),
    onSuccess: refresh,
  })
}

export function useSetGroups() {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: async (body: Schemas['GroupsIn']) =>
      unwrap(await api.PUT('/api/ai/assignments/groups', { body })),
    onSuccess: refresh,
  })
}

export function useSetUserAssignment() {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: async ({ userId, body }: { userId: string; body: Schemas['UserAssignmentIn'] }) =>
      unwrap(
        await api.PUT('/api/ai/assignments/users/{user_id}', {
          params: { path: { user_id: userId } },
          body,
        }),
      ),
    onSuccess: refresh,
  })
}

export function useRemoveUserAssignment() {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: async ({ userId, version }: { userId: string; version: number }) =>
      unwrap(
        await api.DELETE('/api/ai/assignments/users/{user_id}', {
          params: { path: { user_id: userId }, query: { version } },
        }),
      ),
    onSuccess: refresh,
  })
}

/** Allow or stop personal agents for everyone with AI (with the overview's version). */
export function useSetPersonalAgents() {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: async (body: Schemas['PersonalAgentsIn']) =>
      unwrap(await api.PUT('/api/ai/assignments/personal-agents', { body })),
    onSuccess: refresh,
  })
}
