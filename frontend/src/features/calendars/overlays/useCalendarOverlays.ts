import { useMemo } from 'react'
import { hasPermission, useMe } from '@/features/auth/queries'
import { addDays, type Day } from '../dates'
import { useHiddenOverlays } from './kinds'
import { OVERLAY_KINDS, overlaysByDay, type OverlayKind } from './place'
import { useOverlays } from './queries'

/** The overlays of a view's days: the kinds one may have (automations with `ai.use`
 *  or `agent.manage`, as their pages), less those switched off in this browser; on
 *  the named way only the named space's. */
export function useCalendarOverlays({
  range,
  zone,
  spaceId,
}: {
  range: { first: Day; last: Day }
  zone: string
  spaceId: string | undefined
}) {
  const me = useMe()
  const { hidden, toggle } = useHiddenOverlays()
  const runs = hasPermission(me, 'ai.use') || hasPermission(me, 'agent.manage')
  const kinds = useMemo(
    () => OVERLAY_KINDS.filter((kind) => kind !== 'automations' || runs),
    [runs],
  )
  const shown: OverlayKind[] = useMemo(
    // The API's order: tickets, sprints, automations.
    () =>
      (['tickets', 'sprints', 'automations'] as const).filter(
        (k) => kinds.includes(k) && !hidden.has(k),
      ),
    [kinds, hidden],
  )
  const loaded = useOverlays({
    from: range.first,
    to: addDays(range.last, 1),
    kinds: shown,
    timeZone: zone,
  })
  const { items } = loaded
  const days = useMemo(
    () =>
      overlaysByDay(
        shown.length === 0
          ? []
          : items.filter((o) => shown.includes(o.kind) && (!spaceId || o.space_id === spaceId)),
        range,
      ),
    [items, shown, spaceId, range],
  )
  return {
    kinds,
    hidden,
    toggle,
    days,
    error: loaded.isError ? loaded.error : null,
    refetch: loaded.refetch,
  }
}
