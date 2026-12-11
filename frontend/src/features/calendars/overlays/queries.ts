import { api, unwrap } from '@/lib/api'
import { pagedQuery } from '@/lib/paging'
import { calendarKeys } from '../keys'
import { useLoaded } from '../queries'
import type { OverlayKind } from './place'

/** What is asked: the days `[from, to)` (`to` the first day after), the kinds shown
 *  and the viewer's zone (an automation's term lies on its day there). */
export interface OverlayParams {
  from: string
  to: string
  kinds: readonly OverlayKind[]
  timeZone: string
}

export const overlaysQuery = (params: OverlayParams) =>
  pagedQuery(calendarKeys.overlay(params), async (cursor) =>
    unwrap(
      await api.GET('/api/calendar/overlays', {
        params: {
          query: {
            from: params.from,
            to: params.to,
            kinds: params.kinds.join(','),
            time_zone: params.timeZone,
            cursor,
            limit: 100,
          },
        },
      }),
    ),
  )

/** Ticket due days, sprints and automations' next terms of the view's days (plan
 *  M10 decision 16), every page; nothing is asked while no kind is shown. */
export function useOverlays(params: OverlayParams) {
  return useLoaded(overlaysQuery(params), { enabled: params.kinds.length > 0, keep: true })
}
