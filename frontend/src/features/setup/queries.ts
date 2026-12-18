import { queryOptions, useMutation, useQueryClient } from '@tanstack/react-query'
import { meQuery } from '@/features/auth/queries'
import { api, ApiError, unwrap, type Schemas } from '@/lib/api'

/** Whether the setup wizard is open, and whether the server said so. */
export interface SetupStatus {
  open: boolean
  /** False where the status could not be read (it then reads as closed). */
  answered: boolean
}

/** The codes that say the wizard has closed meanwhile (plan Einrichtungsassistent,
 *  decisions 8 and 9). */
const CLOSED_CODES = new Set(['setup.completed', 'setup.not_found'])

export function closedMeanwhile(error: unknown): boolean {
  return error instanceof ApiError && CLOSED_CODES.has(error.code)
}

/** `GET /api/setup/status` (decision 14). Any failure reads as closed: in doubt the
 *  sign-in. A closed answer is kept for good (the wizard never opens again in this
 *  installation); anything else is asked again on the next visit. */
export const setupQuery = queryOptions({
  queryKey: ['setup', 'status'],
  queryFn: async (): Promise<SetupStatus> => {
    try {
      const status = unwrap(await api.GET('/api/setup/status'))
      return { open: status.open, answered: true }
    } catch {
      return { open: false, answered: false }
    }
  },
  staleTime: (query) =>
    query.state.data?.answered === true && !query.state.data.open ? Infinity : 0,
  retry: false,
})

const CLOSED: SetupStatus = { open: false, answered: true }

/** The first step: the code checked (204). `gcTime: 0`: the code leaves memory with
 *  the page. A wizard closed meanwhile is noted as closed. */
export function useCheckSetupCode() {
  const queryClient = useQueryClient()
  return useMutation({
    gcTime: 0,
    mutationFn: async (code: string) => {
      unwrap(await api.POST('/api/setup/code', { body: { code } }))
    },
    onError: (error) => {
      if (closedMeanwhile(error)) queryClient.setQueryData(setupQuery.queryKey, CLOSED)
    },
  })
}

/** The last step: the organisation and its first owner, signed in. Her session is the
 *  answer; the wizard is closed for good either way it ends. `gcTime: 0` as above. */
export function useCompleteSetup() {
  const queryClient = useQueryClient()
  return useMutation({
    gcTime: 0,
    mutationFn: async (body: Schemas['SetupIn']) => unwrap(await api.POST('/api/setup', { body })),
    onSuccess: (me) => {
      queryClient.removeQueries({ predicate: (q) => q.queryKey[0] !== 'auth' })
      queryClient.setQueryData(meQuery.queryKey, me)
      queryClient.setQueryData(setupQuery.queryKey, CLOSED)
    },
    onError: (error) => {
      if (closedMeanwhile(error)) queryClient.setQueryData(setupQuery.queryKey, CLOSED)
    },
  })
}
