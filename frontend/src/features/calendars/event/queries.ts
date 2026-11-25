import { queryOptions, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { activityKeys } from '@/features/messaging/keys'
import { api, unwrap, type Schemas } from '@/lib/api'
import { calendarKeys } from '../keys'
import { retryCalendar } from '../queries'
import type { Target } from './change'

export type EventUpdate = Schemas['EventUpdate']
export type AttendeeIn = Schemas['AttendeeIn']

export const eventQuery = (eventId: string) =>
  queryOptions({
    queryKey: calendarKeys.event(eventId),
    queryFn: async () =>
      unwrap(await api.GET('/api/events/{event_id}', { params: { path: { event_id: eventId } } })),
    retry: retryCalendar,
  })

/** One event in full or redacted (`GET /api/events/{id}`); none while `eventId` is
 *  null. */
export function useEvent(eventId: string | null) {
  return useQuery({ ...eventQuery(eventId ?? ''), enabled: eventId !== null })
}

/** After a write: the windows, every event and the activity (an answer there), not
 *  awaited (a dialog closes at once). A dry run is never asked again (it is a counted
 *  write), nor an event just deleted (`gone`). */
export function useEventsChanged() {
  const queryClient = useQueryClient()
  return (gone?: string) => {
    void queryClient.invalidateQueries({ queryKey: calendarKeys.windows })
    void queryClient.invalidateQueries({
      queryKey: calendarKeys.events,
      predicate: (query) =>
        !query.queryKey.includes('dry-run') && (gone === undefined || query.queryKey[2] !== gone),
    })
    void queryClient.invalidateQueries({ queryKey: activityKeys.all })
  }
}

const patch = async (target: Target, body: EventUpdate, dryRun: boolean) =>
  unwrap(
    await api.PATCH('/api/events/{event_id}', {
      params: {
        path: { event_id: target.eventId },
        query: { scope: target.scope, occurrence: target.occurrence, dry_run: dryRun },
      },
      body,
    }),
  )

/** What a change would drop (`dry_run`): overrides and deleted occurrences that no
 *  longer fit the series. Asked while the scope dialog shows it. */
export function useChangePreview(request: { target: Target; body: EventUpdate } | null) {
  return useQuery({
    queryKey: [...calendarKeys.event(request?.target.eventId ?? ''), 'dry-run', request],
    queryFn: async () => patch(request!.target, request!.body, true),
    enabled: request !== null,
    retry: false,
    gcTime: 0,
  })
}

const putAttendees = async (eventId: string, version: number, attendees: AttendeeIn[]) =>
  unwrap(
    await api.PUT('/api/events/{event_id}/attendees', {
      params: { path: { event_id: eventId } },
      body: { version, attendees },
    }),
  )

/** Makes an event and then invites its attendees (at the version it was made with).
 *  The event stands once made: a failed invitation comes back as `invited` (never
 *  thrown, so the dialog does not offer to make the event again). */
export function useCreateEvent() {
  const changed = useEventsChanged()
  return useMutation({
    mutationFn: async ({
      calendarId,
      body,
      attendees,
    }: {
      calendarId: string
      body: Schemas['EventCreate']
      attendees: AttendeeIn[]
    }) => {
      const event = unwrap(
        await api.POST('/api/calendars/{calendar_id}/events', {
          params: { path: { calendar_id: calendarId } },
          body,
        }),
      )
      let invited: unknown = null
      if (attendees.length > 0) {
        try {
          await putAttendees(event.id, event.version, attendees)
        } catch (error) {
          invited = error
        }
      }
      return { event, invited }
    },
    onSettled: () => changed(),
  })
}

export function useChangeEvent() {
  const changed = useEventsChanged()
  return useMutation({
    mutationFn: ({ target, body }: { target: Target; body: EventUpdate }) =>
      patch(target, body, false),
    onSettled: () => changed(),
  })
}

export function useDeleteEvent() {
  const changed = useEventsChanged()
  return useMutation({
    mutationFn: async (target: Target) =>
      unwrap(
        await api.DELETE('/api/events/{event_id}', {
          params: {
            path: { event_id: target.eventId },
            query: { scope: target.scope, occurrence: target.occurrence, version: target.version },
          },
        }),
      ),
    onSettled: (_data, _error, target) => changed(target.eventId),
  })
}

/** Sets the event's whole list of attendees at the version read. */
export function useSetAttendees() {
  const changed = useEventsChanged()
  return useMutation({
    mutationFn: ({
      eventId,
      version,
      attendees,
    }: {
      eventId: string
      version: number
      attendees: AttendeeIn[]
    }) => putAttendees(eventId, version, attendees),
    onSettled: () => changed(),
  })
}
