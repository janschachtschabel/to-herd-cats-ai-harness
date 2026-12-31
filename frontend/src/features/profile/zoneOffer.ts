import { useEffect, useRef } from 'react'
import { useMe } from '@/features/auth/queries'
import { viewerZone } from '@/features/automations/zoned'
import { ApiError } from '@/lib/api'
import { isUnattended } from '@/lib/attention'
import { useChangeTimeZone } from './queries'

// The calendar's name of the time it asked there: whoever was offered then stays so.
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

/** Stores the browser's time zone for a person who has none, right after she signed in
 *  (the app shell): the calendar, all-day busy times and automatic tasks set up in words
 *  read it, whether or not she ever opens the calendar. Once per browser and person: this
 *  browser counts as offered once that question settled (stored, or refused as a zone the
 *  server does not know, 422) and whenever it sees a stored zone, so one she clears in the
 *  profile afterwards stays cleared here (R12a-5). Another browser may still offer its own
 *  once. A tab nobody attends writes nothing; it asks the next time the app is opened. */
export function useOfferZone(): void {
  const me = useMe()
  const userId = me?.user.id
  const stored = me?.user.time_zone ?? null
  const asked = useRef<string | null>(null)
  const { mutate } = useChangeTimeZone({
    // The mutation's own callback: it runs even after the shell was left. A conflict, a
    // limit or a failure asks again on a later visit.
    onSettled: (error) => {
      const settled = !error || (error instanceof ApiError && error.status === 422)
      if (settled && asked.current) markOffered(asked.current)
    },
  })
  useEffect(() => {
    if (!me || !userId) return
    if (stored !== null) {
      markOffered(userId)
      return
    }
    if (asked.current === userId || offered(userId) || isUnattended()) return
    asked.current = userId
    mutate({ timeZone: viewerZone(), version: me.user.version })
  }, [me, userId, stored, mutate])
}
