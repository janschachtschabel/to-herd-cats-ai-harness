import { queryOptions, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'

export type CalendarSettings = Schemas['CalendarSettingsOut']

/** The organisation's calendar switches (`calendar.manage`). */
export const calendarSettingsQuery = queryOptions({
  queryKey: ['admin', 'calendar-settings'],
  queryFn: async (): Promise<CalendarSettings> =>
    unwrap(await api.GET('/api/admin/calendar-settings')),
})

export function useCalendarSettings() {
  return useQuery(calendarSettingsQuery)
}

/** Saves the switches named (one left out stays) at the version read (409
 *  `calendar.settings_version_conflict` otherwise); audited. Switching feeds off ends
 *  every live feed for good. */
export function useSaveCalendarSettings() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: Schemas['CalendarSettingsIn']) =>
      unwrap(await api.PUT('/api/admin/calendar-settings', { body })),
    onSuccess: (saved) => queryClient.setQueryData(calendarSettingsQuery.queryKey, saved),
  })
}

export interface Switches {
  sync_enabled: boolean
  feeds_enabled: boolean
}

/** Only the switches that differ from `stored`, at `version`. */
export function settingsBody(
  stored: Switches,
  chosen: Switches,
  version: number,
): Schemas['CalendarSettingsIn'] {
  return {
    ...(chosen.sync_enabled !== stored.sync_enabled ? { sync_enabled: chosen.sync_enabled } : {}),
    ...(chosen.feeds_enabled !== stored.feeds_enabled
      ? { feeds_enabled: chosen.feeds_enabled }
      : {}),
    version,
  }
}
