import { useMe } from '@/features/auth/queries'
import { isZone, viewerZone } from '@/features/automations/zoned'

/** The zone the calendar and the activity's calendar entries show days and times in,
 *  read only: the person's own (profile, plan M10 decision 9 as changed in task 12a)
 *  when this browser knows it, else the browser's. The app shell stores the browser's
 *  for whoever has none (`profile/zoneOffer.ts`). */
export function useViewerZone(): string {
  const stored = useMe()?.user.time_zone ?? null
  return stored && isZone(stored) ? stored : viewerZone()
}
