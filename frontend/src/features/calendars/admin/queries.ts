import { queryOptions, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { meQuery } from '@/features/auth/queries'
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
 *  every live feed for good. `calendar.feed` and `calendar.sync` follow the switches,
 *  so `/auth/me` is read again. */
export function useSaveCalendarSettings() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: Schemas['CalendarSettingsIn']) =>
      unwrap(await api.PUT('/api/admin/calendar-settings', { body })),
    onSuccess: (saved) => {
      queryClient.setQueryData(calendarSettingsQuery.queryKey, saved)
      void queryClient.invalidateQueries({ queryKey: meQuery.queryKey })
    },
  })
}

export interface Switches {
  sync_enabled: boolean
  feeds_enabled: boolean
}

/** The switches the person touched that differ from the row as it stands now, at
 *  `version` (both the current ones after a reload): a switch she left alone is never
 *  sent, whatever someone else made of it meanwhile (review M11 R7-2). */
export function settingsBody(
  stored: Switches,
  touched: Partial<Switches>,
  version: number,
): Schemas['CalendarSettingsIn'] {
  const body: Schemas['CalendarSettingsIn'] = { version }
  for (const name of ['sync_enabled', 'feeds_enabled'] as const) {
    const value = touched[name]
    if (value !== undefined && value !== stored[name]) body[name] = value
  }
  return body
}

/** What the form shows: the touched switches as the person set them, the others as
 *  stored now. */
export function shownSwitches(stored: Switches, touched: Partial<Switches>): Switches {
  return {
    sync_enabled: touched.sync_enabled ?? stored.sync_enabled,
    feeds_enabled: touched.feeds_enabled ?? stored.feeds_enabled,
  }
}
