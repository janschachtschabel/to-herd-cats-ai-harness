import { keepPreviousData, useInfiniteQuery, useQuery } from '@tanstack/react-query'
import { useEffect } from 'react'
import { api, ApiError, unwrap, type Schemas } from '@/lib/api'
import { spaceQuery } from '@/features/spaces/queries'
import { pageFailure, pagedQuery } from '@/lib/paging'
import type { StoredEvent } from './event/form'
import { calendarKeys } from './keys'
import { seriesOccurrence } from './linkedSeries'

export type Calendar = Schemas['CalendarOut']
export type Occurrence = Schemas['OccurrenceOut']

/** The window's pages: 100 occurrences each, the most the API gives. */
const PAGE_SIZE = 100

export const calendarsQuery = pagedQuery(calendarKeys.calendars, async (cursor) =>
  unwrap(await api.GET('/api/calendars', { params: { query: { cursor, limit: PAGE_SIZE } } })),
)

export const spaceCalendarsQuery = (spaceId: string) =>
  pagedQuery(calendarKeys.space(spaceId), async (cursor) =>
    unwrap(
      await api.GET('/api/spaces/{space_id}/calendars', {
        params: { path: { space_id: spaceId }, query: { cursor, limit: PAGE_SIZE } },
      }),
    ),
  )

/** The spaces one's calendars belong to, every page (without other people's
 *  personal spaces, whose calendars one does not list). */
export const calendarSpacesQuery = pagedQuery(calendarKeys.spaceNames, async (cursor) =>
  unwrap(
    await api.GET('/api/spaces', {
      params: { query: { cursor, limit: PAGE_SIZE, include_others_personal: false } },
    }),
  ),
)

/** What the window is asked for. `spaceId`: the named way, this space's events alone;
 *  `q`: titles. Hidden calendars are never sent (`calendar_ids` would also drop what
 *  one sees in calendars the list does not hold): the page filters what loaded. */
export interface WindowParams {
  from: string
  to: string
  timeZone: string
  spaceId?: string | undefined
  q?: string | undefined
}

export const windowQuery = (params: WindowParams) =>
  pagedQuery(calendarKeys.window(params), async (cursor) =>
    unwrap(
      await api.GET('/api/calendar/events', {
        params: {
          query: {
            from: params.from,
            to: params.to,
            time_zone: params.timeZone,
            space_id: params.spaceId,
            q: params.q || undefined,
            cursor,
            limit: PAGE_SIZE,
          },
        },
      }),
    ),
  )

type Paged<T> = ReturnType<typeof pagedQuery<T>>

/** Calendar queries ask again once after a failure of the server or the network, never
 *  after a refusal (4xx): a 422 `calendar.window_too_dense` is the server's dearest
 *  answer and would only come again. */
export function retryCalendar(failures: number, error: Error): boolean {
  if (error instanceof ApiError && error.status >= 400 && error.status < 500) return false
  return failures < 1
}

/** A paged list; `everything`: each next page is fetched as soon as the one before
 *  arrived (what is loaded shows at once), until the last or an error. `keep`: while
 *  other params load, the last answer stays (`isPlaceholder`), so a view stays put. */
export function useLoaded<T>(
  options: Paged<T>,
  { everything = true, enabled = true, keep = false } = {},
) {
  const query = useInfiniteQuery({
    ...options,
    enabled,
    retry: retryCalendar,
    ...(keep ? { placeholderData: keepPreviousData } : {}),
  })
  const { hasNextPage, isFetchingNextPage, isError, isPlaceholderData, fetchNextPage } = query
  useEffect(() => {
    if (
      everything &&
      enabled &&
      hasNextPage &&
      !isFetchingNextPage &&
      !isError &&
      !isPlaceholderData
    )
      void fetchNextPage()
  }, [
    everything,
    enabled,
    hasNextPage,
    isFetchingNextPage,
    isError,
    isPlaceholderData,
    fetchNextPage,
  ])
  return {
    items: query.data?.pages.flatMap((page) => page.items) ?? [],
    isPending: enabled && query.isPending,
    isPlaceholder: isPlaceholderData,
    isError: query.isError,
    error: query.error,
    /** A further page failed: what is listed stays, `loadMore` asks for it again. */
    moreError: pageFailure(query).moreError,
    /** When it last failed (0: never), for what waits on its next answer. */
    failedAt: query.errorUpdatedAt,
    refetch: () => void query.refetch(),
    hasMore: query.hasNextPage && !isPlaceholderData,
    loadingMore: query.isFetchingNextPage,
    loadMore: () => void query.fetchNextPage(),
  }
}

/** The calendars of the spaces one belongs to (the first call makes one's defaults). */
export function useCalendars({ enabled = true } = {}) {
  return useLoaded(calendarsQuery, { enabled })
}

/** One space's calendars (for an admin outside it the named, audited way). */
export function useSpaceCalendars(spaceId: string | undefined) {
  return useLoaded(spaceCalendarsQuery(spaceId ?? ''), { enabled: Boolean(spaceId) })
}

/** The occurrences in a window. `everything` loads page after page (the grid views);
 *  without it the next page comes with `loadMore` (the agenda). */
export function useWindow(params: WindowParams, { everything = true } = {}) {
  return useLoaded(windowQuery(params), { everything, keep: true })
}

export function useCalendarSpaces({ enabled = true } = {}) {
  return useLoaded(calendarSpacesQuery, { enabled })
}

/** The occurrence a link to a series without one opens (`linkedSeries`, RC-M10a-7),
 *  from the occurrences of one's own events in its calendar (`mine`); null when none
 *  is found or the search fails (the series then opens as itself). Asked once per
 *  link: the key lies outside `calendars`, so no refresh asks again. */
export function useSeriesOccurrence(series: StoredEvent | undefined, zone: string) {
  return useQuery({
    queryKey: ['calendar-linked-series', series?.id, series?.version, zone],
    queryFn: () =>
      seriesOccurrence(series!, Date.now(), async (from, to, cursor) =>
        unwrap(
          await api.GET('/api/calendar/events', {
            params: {
              query: {
                from,
                to,
                time_zone: zone,
                calendar_ids: [series!.calendar_id],
                mine: true,
                cursor,
                limit: PAGE_SIZE,
              },
            },
          }),
        ),
      ).catch(() => null),
    enabled: series !== undefined,
    staleTime: Infinity,
    gcTime: 0,
    retry: false,
  })
}

/** The space named in the address (`/calendar?space=<id>`), if any. */
export function useNamedSpace(spaceId: string | undefined) {
  return useQuery({ ...spaceQuery(spaceId ?? ''), enabled: Boolean(spaceId), retry: retryCalendar })
}
