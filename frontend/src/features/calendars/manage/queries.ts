import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { calendarKeys } from '../keys'
import type { Calendar } from '../queries'

/** Making, changing and archiving calendars (`calendar.moderate`). Afterwards every
 *  calendar query is stale: the lists name and tone them, the windows hold their
 *  events (an archived calendar's are gone). */
export function useCalendarMutations() {
  const queryClient = useQueryClient()
  const refresh = () => void queryClient.invalidateQueries({ queryKey: calendarKeys.all })
  const create = useMutation({
    mutationFn: async ({ spaceId, body }: { spaceId: string; body: Schemas['CalendarCreate'] }) =>
      unwrap(
        await api.POST('/api/spaces/{space_id}/calendars', {
          params: { path: { space_id: spaceId } },
          body,
        }),
      ),
    onSuccess: refresh,
  })
  const update = useMutation({
    mutationFn: async ({ id, body }: { id: string; body: Schemas['CalendarUpdate'] }) =>
      unwrap(
        await api.PATCH('/api/calendars/{calendar_id}', {
          params: { path: { calendar_id: id } },
          body,
        }),
      ),
    onSuccess: refresh,
  })
  const archive = useMutation({
    mutationFn: async (calendar: Pick<Calendar, 'id' | 'version'>) =>
      unwrap(
        await api.DELETE('/api/calendars/{calendar_id}', {
          params: { path: { calendar_id: calendar.id }, query: { version: calendar.version } },
        }),
      ),
    onSuccess: refresh,
  })
  return { create, update, archive }
}

/** The calendar lists asked again (after a 409: the version others wrote). */
export function useReloadCalendars() {
  const queryClient = useQueryClient()
  return () =>
    Promise.all([
      queryClient.refetchQueries({ queryKey: calendarKeys.calendars }, { throwOnError: true }),
      queryClient.refetchQueries({ queryKey: calendarKeys.spaces }, { throwOnError: true }),
    ])
}
