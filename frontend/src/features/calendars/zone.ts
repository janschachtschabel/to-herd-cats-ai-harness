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

/** The zone the calendar shows its days and times in: the person's own (profile,
 *  plan M10 decision 9), else the browser's. On the first calendar visit in this
 *  browser without one, the browser's is stored for her (working hours and all-day
 *  busy times read it); one she clears in the profile afterwards stays cleared here. */
export function useCalendarZone(): string {
  const me = useMe()
  const change = useChangeTimeZone()
  const asked = useRef(false)
  const userId = me?.user.id
  const stored = me?.user.time_zone ?? null
  const { mutate } = change
  useEffect(() => {
    if (!me || !userId || stored !== null || asked.current || offered(userId)) return
    asked.current = true
    mutate(
      { timeZone: viewerZone(), version: me.user.version },
      {
        // Asked once: stored, or refused as a zone the server does not know (422);
        // a conflict, a limit or a failure asks again on a later visit.
        onSettled: (_, error) => {
          if (!error || (error instanceof ApiError && error.status === 422)) markOffered(userId)
        },
      },
    )
  }, [me, userId, stored, mutate])
  return stored && isZone(stored) ? stored : viewerZone()
}
