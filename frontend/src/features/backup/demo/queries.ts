import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, ApiError, unwrap, type Schemas } from '@/lib/api'
import type { Locale } from '@/lib/i18n'
import { backupKeys } from '../queries'

export type Demo = Schemas['DemoOut']
export type DemoLoad = Schemas['DemoLoadOut']
export type DemoPerson = Schemas['DemoPersonOut']

/** Under `backupKeys.all`: `backup.changed` (each step of a load tells it) reloads it. */
export const demoKey = [...backupKeys.all, 'demo'] as const

/** Every few seconds while a load runs, in case a live event is missed. */
const WHILE_RUNNING_MS = 5_000

/** The demo data's state; null where the installation offers none (404: switched off
 *  by `HERD_DEMO_ENABLED`, or not an owner). A 4xx is never retried. */
export function useDemo(enabled = true) {
  return useQuery({
    enabled,
    queryKey: demoKey,
    queryFn: async (): Promise<Demo | null> => {
      try {
        return unwrap(await api.GET('/api/admin/demo'))
      } catch (error) {
        if (error instanceof ApiError && error.status === 404) return null
        throw error
      }
    },
    retry: (count, error) => !(error instanceof ApiError && error.status < 500) && count < 1,
    refetchInterval: (query) =>
      query.state.data?.load?.state === 'running' ? WHILE_RUNNING_MS : false,
  })
}

export interface DemoLoadBody {
  people_password: string
  confirm?: string
  language?: Locale
}

/** Start a load. `gcTime: 0`: the password leaves memory with the dialog. A 409
 *  `demo.running` (someone else started one) reloads the state. */
export function useLoadDemo() {
  const queryClient = useQueryClient()
  return useMutation({
    gcTime: 0,
    mutationFn: async (body: DemoLoadBody) => unwrap(await api.POST('/api/admin/demo', { body })),
    onSettled: () => queryClient.invalidateQueries({ queryKey: demoKey }),
  })
}

/** Deactivate the three demo people (they can no longer sign in). */
export function useLockDemoPeople() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async () => unwrap(await api.POST('/api/admin/demo/lock-people')),
    onSuccess: (demo) => queryClient.setQueryData(demoKey, demo),
    onSettled: () => queryClient.invalidateQueries({ queryKey: demoKey }),
  })
}
