import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, unwrap } from '@/lib/api'
import { calendarKeys } from '../keys'
import { retryCalendar } from '../queries'

/** Under the event's key: a refresh of the event (live, after a write) asks again. */
export const remindersKey = (eventId: string) =>
  [...calendarKeys.event(eventId), 'reminders'] as const

/** One's reminders of an event of one's lists (404 `event.not_found` otherwise). */
export function useReminders(eventId: string) {
  return useQuery({
    queryKey: remindersKey(eventId),
    queryFn: async () =>
      unwrap(
        await api.GET('/api/events/{event_id}/reminders', {
          params: { path: { event_id: eventId } },
        }),
      ).minutes,
    retry: retryCalendar,
  })
}

/** Sets one's reminders at the event's version read (it stays as it is); a 409 (the
 *  event changed) reads the event and its reminders again. */
export function useSetReminders(eventId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ minutes, version }: { minutes: number[]; version: number }) =>
      unwrap(
        await api.PUT('/api/events/{event_id}/reminders', {
          params: { path: { event_id: eventId } },
          body: { minutes, version },
        }),
      ).minutes,
    onSuccess: (minutes) => queryClient.setQueryData(remindersKey(eventId), minutes),
    onError: () => void queryClient.invalidateQueries({ queryKey: calendarKeys.event(eventId) }),
  })
}
