import type { QueryKey } from '@tanstack/react-query'
import { useCallback, useState } from 'react'
import type { Day } from './dates'
import { inWindow } from './event/live'
import { useWindowRead, type WindowRead } from './event/step'
import { useLinkedEvent, type Linked } from './linked'
import type { Occurrence, useWindow } from './queries'
import type { CalendarSearch } from './search'

/** The opened event of the calendar page: what was clicked or linked (M10a-C-8), how
 *  the window holds it now (`found`, M10a-C-1) and what its last answer was read
 *  against (`window`, RC-M10a-5). */
export function useOpening({
  search,
  events,
  windowKey,
  zone,
  agenda,
  remember,
  leave,
}: {
  search: CalendarSearch
  events: ReturnType<typeof useWindow>
  windowKey: QueryKey
  zone: string
  agenda: boolean
  remember: () => void
  /** Changes the address in place (`replace`). */
  leave: (keys: Partial<CalendarSearch>) => void
}) {
  const [opened, setOpened] = useState<Linked | null>(null)
  const open = useCallback(
    (linked: Linked) => {
      remember()
      setOpened(linked)
    },
    [remember],
  )
  const openEvent = useCallback(
    (occurrence: Occurrence) => open({ occurrence, whole: false }),
    [open],
  )
  useLinkedEvent({
    eventId: search.event,
    at: search.occurrence,
    items: events.items,
    settled:
      !events.isPending && !events.isPlaceholder && (!events.hasMore || agenda || events.isError),
    zone,
    onOpen: open,
    onMove: useCallback((to: { date: Day; occurrence: string }) => leave(to), [leave]),
    onDone: useCallback(() => leave({ event: undefined, occurrence: undefined }), [leave]),
  })
  const answered = !events.isPending && !events.isPlaceholder && !events.isError
  const found = opened
    ? inWindow(opened.occurrence, events.items, { answered, complete: !events.hasMore })
    : null
  const read = useWindowRead(windowKey, opened?.occurrence.event_id ?? null)
  const window: WindowRead = { read, failedAt: events.failedAt, refresh: events.refetch }
  return { opened, openEvent, close: () => setOpened(null), found, window, answered }
}
