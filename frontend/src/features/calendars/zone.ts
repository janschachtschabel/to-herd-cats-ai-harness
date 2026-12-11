import { useEffect, useRef } from 'react'
import { useMe } from '@/features/auth/queries'
import { isZone, viewerZone } from '@/features/automations/zoned'
import { useChangeTimeZone } from '@/features/profile/queries'
import { ApiError } from '@/lib/api'

const OFFERED = 'herd.calendar.zoneOffered:'

function offered(userId: string): boolean {
  try {
    return localStorage.getItem(OFFERED + userId) !== null
  } catch {
    return true // no storage: never ask on every visit
  }
}

function markOffered(userId: string): void {
  try {
    localStorage.setItem(OFFERED + userId, '1')
  } catch {
    // Nothing to remember it in.
  }
}

/** The zone calendar times are shown in, read only: the person's own (profile, plan
 *  M10 decision 9 as changed in task 12a) when this browser knows it, else the
 *  browser's. The activity's calendar entries use it too (M10a-C-3); only the
 *  calendar page offers to store the browser's (`useCalendarZone`). */
export function useViewerZone(): string {
  const stored = useMe()?.user.time_zone ?? null
  return stored && isZone(stored) ? stored : viewerZone()
}

/** The zone the calendar shows its days and times in: the person's own (profile,
 *  plan M10 decision 9 as changed in task 12a), else the browser's. On the first
 *  calendar visit in this browser without one, the browser's is stored for her
 *  (working hours and all-day busy times read it). This browser counts as offered
 *  once that question settled (stored, or refused as a zone the server does not
 *  know, 422) and whenever the calendar sees a stored zone: one she clears in the
 *  profile afterwards stays cleared here (R12a-5). Another browser may still offer
 *  its own once (the marker lives in this browser alone). */
export function useCalendarZone(): string {
  const me = useMe()
  const userId = me?.user.id
  const stored = me?.user.time_zone ?? null
  const { mutate } = useChangeTimeZone({
    // The mutation's own callback: it runs even after the calendar was left. A
    // conflict, a limit or a failure asks again on a later visit.
    onSettled: (error) => {
      if (userId && (!error || (error instanceof ApiError && error.status === 422)))
        markOffered(userId)
    },
  })
  const asked = useRef(false)
  useEffect(() => {
    if (!me || !userId) return
    if (stored !== null) {
      markOffered(userId)
      return
    }
    if (asked.current || offered(userId)) return
    asked.current = true
    mutate({ timeZone: viewerZone(), version: me.user.version })
  }, [me, userId, stored, mutate])
  return useViewerZone()
}
