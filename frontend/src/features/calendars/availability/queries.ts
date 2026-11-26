import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { retryCalendar } from '../queries'

export type FreeSlotsIn = Omit<Schemas['FreeSlotsIn'], 'cursor'>

/** Each question is counted (60 per asker in 10 minutes, both routes together), so
 *  its keys lie outside `calendars`: no refresh of the calendar asks them again. */
const freeBusyKey = (
  people: readonly string[],
  from: string,
  to: string,
  exceptEvent: string | undefined,
) => ['calendar-freebusy', people, from, to, exceptEvent ?? null] as const

/** People's busy times in `[from, to)` (instants only; agents always free; who is
 *  too dense to compute in `not_computable`). Asked once per question and kept a
 *  minute; nothing while `enabled` is off or nobody is asked. `exceptEvent`: the
 *  event being changed, left out by the server when the asker sees it in full. */
export function useFreeBusy(
  people: readonly string[],
  from: string,
  to: string,
  { enabled = true, exceptEvent }: { enabled?: boolean; exceptEvent?: string | undefined } = {},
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
            ...(exceptEvent ? { except_event: exceptEvent } : {}),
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
    queryKey: ['calendar-free-slots', input, round] as const,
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
