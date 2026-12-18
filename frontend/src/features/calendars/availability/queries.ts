import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { retryCalendar } from '../queries'
import { FREE_SLOTS_ROOT, FREEBUSY_ROOT } from '../keys'

export type FreeSlotsIn = Omit<Schemas['FreeSlotsIn'], 'cursor'>

/** The event being changed, which the server leaves out of everyone's busy times: a
 *  row, and for an occurrence of a series (not an override) that occurrence alone, as
 *  the wall time of `PATCH /api/events/{id}`'s `occurrence` (re-check RC12a-1). */
export interface LeftOut {
  event: string
  occurrence: string | null
}

/** The question's fields for what is left out (none without it). */
export function leftOutBody(
  leftOut: LeftOut | undefined,
): Pick<Schemas['FreeBusyIn'], 'except_event' | 'except_occurrence'> {
  if (!leftOut) return {}
  return leftOut.occurrence
    ? { except_event: leftOut.event, except_occurrence: leftOut.occurrence }
    : { except_event: leftOut.event }
}

/** Each question is counted (60 per asker in 10 minutes, both routes together), so
 *  its keys lie outside `calendars`: no refresh of the calendar asks them again. */
const freeBusyKey = (
  people: readonly string[],
  from: string,
  to: string,
  exceptEvent: LeftOut | undefined,
) =>
  [
    FREEBUSY_ROOT,
    people,
    from,
    to,
    exceptEvent?.event ?? null,
    exceptEvent?.occurrence ?? null,
  ] as const

/** People's busy times in `[from, to)` (instants only; agents always free; who is
 *  too dense to compute in `not_computable`). Asked once per question and kept a
 *  minute; nothing while `enabled` is off or nobody is asked. `exceptEvent`: the
 *  event being changed, left out by the server when the asker sees it in full. */
export function useFreeBusy(
  people: readonly string[],
  from: string,
  to: string,
  { enabled = true, exceptEvent }: { enabled?: boolean; exceptEvent?: LeftOut | undefined } = {},
) {
  return useQuery({
    queryKey: freeBusyKey(people, from, to, exceptEvent),
    queryFn: async () =>
      unwrap(
        await api.POST('/api/calendar/freebusy', {
          body: {
            people: [...people],
            start: from,
            end: to,
            ...leftOutBody(exceptEvent),
          },
        }),
      ),
    enabled: enabled && people.length > 0,
    retry: retryCalendar,
    staleTime: 60_000,
    refetchOnWindowFocus: false,
  })
}

/** Free slots where everyone asked is free, page by page („Weitere Vorschläge“);
 *  asked only once `input` is given (the search's button), never again by itself;
 *  each `round` (a press of the button) asks afresh, and nothing is kept after. */
export function useFreeSlots(input: FreeSlotsIn | null, round = 0) {
  return useInfiniteQuery({
    queryKey: [FREE_SLOTS_ROOT, input, round] as const,
    queryFn: async ({ pageParam }) =>
      unwrap(
        await api.POST('/api/calendar/free-slots', {
          body: { ...input!, cursor: pageParam ?? null },
        }),
      ),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (last) => last.next_cursor ?? undefined,
    enabled: input !== null,
    retry: retryCalendar,
    staleTime: Infinity,
    gcTime: 0,
    refetchOnWindowFocus: false,
  })
}
