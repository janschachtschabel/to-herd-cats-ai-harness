import { queryOptions, useQuery } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'

export type SystemInfo = Schemas['SystemInfoOut']
export type SystemSetting = Schemas['SettingOut']

/** What the operator configured (`GET /api/admin/system`, `audit.read`): it changes
 *  only with a restart, so it is read once a page. */
export const systemInfoQuery = queryOptions({
  queryKey: ['admin', 'system'] as const,
  queryFn: async (): Promise<SystemInfo> => unwrap(await api.GET('/api/admin/system')),
  staleTime: 5 * 60_000,
})

export function useSystemInfo(enabled = true) {
  return useQuery({ ...systemInfoQuery, enabled })
}
