import { queryOptions, useMutation, useQuery } from '@tanstack/react-query'
import { api, unwrap, type ActivityCalendarEvent, type Schemas } from '@/lib/api'
import { useEventsChanged } from '../event/queries'
import { calendarKeys } from '../keys'
import { retryCalendar } from '../queries'

export type Attendee = Schemas['AttendeeOut']
export type Answer = Exclude<Schemas['Response'], 'needs_action'>

/** An event has at most 100 attendees (`MAX_ATTENDEES`): one page holds them all. */
const ALL_ATTENDEES = 100

export const attendeesQuery = (eventId: string) =>
  queryOptions({
    queryKey: [...calendarKeys.event(eventId), 'attendees'] as const,
    queryFn: async () =>
      unwrap(
        await api.GET('/api/events/{event_id}/attendees', {
          params: { path: { event_id: eventId }, query: { limit: ALL_ATTENDEES } },
        }),
      ).items,
    retry: retryCalendar,
  })

/** The event as an `.ics` file, to pass on to addresses outside the system (a series
 *  with its overrides; `GET /api/events/{id}.ics`). */
export function eventIcsUrl(eventId: string): string {
  return `/api/events/${encodeURIComponent(eventId)}.ics`
}

/** The attendees of an event one sees in full (403 `event.private` otherwise). */
export function useAttendees(eventId: string | null, { enabled = true } = {}) {
  return useQuery({ ...attendeesQuery(eventId ?? ''), enabled: enabled && eventId !== null })
}

const respond = async (eventId: string, response: Answer, version: number) =>
  unwrap(
    await api.POST('/api/events/{event_id}/response', {
      params: { path: { event_id: eventId } },
      body: { response, version },
    }),
  )

/** One's answer at the event's version read; a 409 (the event changed) reloads it. */
export function useRespond() {
  const changed = useEventsChanged()
  return useMutation({
    mutationFn: ({
      eventId,
      response,
      version,
    }: {
      eventId: string
      response: Answer
      version: number
    }) => respond(eventId, response, version),
    onSettled: () => changed(),
  })
}

/** Thrown when the event moved since the activity entry showed it: the person answers
 *  only to times she has seen. */
export class InvitationMoved extends Error {
  constructor() {
    super('calendar.invitation_moved')
  }
}

/** An answer from the activity view: the entry names the event's times but not its
 *  version, so the event is read first; if its times differ from the entry's the
 *  answer is not sent (`InvitationMoved`) and the activity reloads. */
export function useAnswerInvitation() {
  const changed = useEventsChanged()
  return useMutation({
    mutationFn: async ({ event, response }: { event: ActivityCalendarEvent; response: Answer }) => {
      const stored = unwrap(
        await api.GET('/api/events/{event_id}', { params: { path: { event_id: event.id } } }),
      )
      const same = (a: string, b: string) => Date.parse(a) === Date.parse(b)
      if (!same(stored.starts_at, event.starts_at) || !same(stored.ends_at, event.ends_at))
        throw new InvitationMoved()
      return respond(event.id, response, stored.version)
    },
    onSettled: () => changed(),
  })
}
