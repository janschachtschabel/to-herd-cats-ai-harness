import { useEffect, useMemo, useRef } from 'react'
import { isoToZoned } from '@/features/automations/zoned'
import type { CalendarGroup } from './CalendarList'
import type { Day } from './dates'
import { kindOf } from './event/change'
import type { StoredEvent } from './event/form'
import { useEvent } from './event/queries'
import { useSeriesOccurrence, type Occurrence } from './queries'

/** The occurrence `event` names in the window (an override of it too): the one
 *  starting at `at` when given, else its first. */
function linkedIn(items: readonly Occurrence[], eventId: string, at: string | undefined) {
  const own = items.filter((o) => o.event_id === eventId || o.series_id === eventId)
  if (!at) return own[0]
  return own.find((o) => Date.parse(o.start) === Date.parse(at))
}

/** An occurrence made from the stored row, where the window does not hold it: a single
 *  event or an override as it is; a series at `at` has no recurrence id here, so the
 *  look at it finds no such occurrence and says so (M10a-C-1); a series without `at`
 *  opens as itself (`whole`). */
function occurrenceOf(stored: StoredEvent, at: string | undefined): Occurrence {
  const length = Date.parse(stored.ends_at) - Date.parse(stored.starts_at)
  const start = at ?? stored.starts_at
  return {
    event_id: stored.id,
    calendar_id: stored.calendar_id,
    space_id: stored.space_id,
    series_id: stored.series_id,
    start,
    end: at ? new Date(Date.parse(at) + length).toISOString() : stored.ends_at,
    all_day: stored.all_day,
    recurring: kindOf(stored) !== 'single',
    recurrence_id: stored.recurrence_id,
    title: stored.title,
    location: stored.location,
    status: stored.status,
    visibility: stored.visibility,
    busy: stored.busy,
    redacted: stored.redacted,
  }
}

/** An event that cannot be read (gone, or not to be seen): the look at it says so. */
function unread(eventId: string): Occurrence {
  return {
    event_id: eventId,
    calendar_id: '',
    space_id: '',
    series_id: null,
    start: new Date(0).toISOString(),
    end: new Date(0).toISOString(),
    all_day: false,
    recurring: false,
    recurrence_id: null,
    title: null,
    location: null,
    status: 'confirmed',
    visibility: 'default',
    busy: true,
    redacted: false,
  }
}

/** What the address opens: an occurrence, or a series as itself (`whole`). */
export interface Linked {
  occurrence: Occurrence
  whole: boolean
}

/** Opens the event the address names (`event`, `occurrence`; review M10a-C-8) once
 *  the window could hold it (`settled`): from the window, else from its stored row;
 *  then `onDone` takes both out of the address. A series named without an occurrence
 *  that the window lacks moves the address to its next live occurrence from now, else
 *  its last (`onMove`: day and start, RC-M10a-7); with none found it opens as itself. */
export function useLinkedEvent({
  eventId,
  at,
  items,
  settled,
  zone,
  onOpen,
  onMove,
  onDone,
}: {
  eventId: string | undefined
  at: string | undefined
  items: readonly Occurrence[]
  settled: boolean
  zone: string
  onOpen: (linked: Linked) => void
  onMove: (to: { date: Day; occurrence: string }) => void
  onDone: () => void
}) {
  const match = useMemo(
    () => (eventId ? linkedIn(items, eventId, at) : undefined),
    [items, eventId, at],
  )
  const stored = useEvent(eventId && settled && !match ? eventId : null)
  const series = stored.data && !at && kindOf(stored.data) === 'series' ? stored.data : undefined
  const search = useSeriesOccurrence(series, zone)
  const next = series ? search.data : undefined
  const opening = useMemo((): Linked | null => {
    if (!eventId || !settled) return null
    if (match) return { occurrence: match, whole: false }
    if (stored.data && series) {
      if (search.isPending || next) return null
      return { occurrence: occurrenceOf(stored.data, undefined), whole: true }
    }
    if (stored.data) return { occurrence: occurrenceOf(stored.data, at), whole: false }
    return stored.isError ? { occurrence: unread(eventId), whole: false } : null
  }, [eventId, settled, match, stored.data, stored.isError, at, series, search.isPending, next])
  // Once per occurrence found: the address then names it, and the window of its day
  // opens it.
  const moved = useRef<Occurrence | null>(null)
  useEffect(() => {
    if (!next || moved.current === next) return
    moved.current = next
    const date = next.all_day ? next.start.slice(0, 10) : isoToZoned(next.start, zone).date
    onMove({ date, occurrence: next.start })
  }, [next, zone, onMove])
  // Once per address: the page takes it out of the address right after.
  const handled = useRef<Linked | null>(null)
  useEffect(() => {
    if (!opening || handled.current === opening) return
    handled.current = opening
    onOpen(opening)
    onDone()
  }, [opening, onOpen, onDone])
}

type Listed = CalendarGroup['calendars'][number]

/** Opens the dialog of the subscription calendar the address names (`subscription`;
 *  M10a-C-8) once the list holds it among those whose subscription one looks after
 *  (`moderate`), then `onDone` takes it out of the address; a calendar the answered
 *  list (`known`) lacks opens nothing. */
export function useLinkedSubscription({
  calendarId,
  groups,
  known,
  onOpen,
  onDone,
}: {
  calendarId: string | undefined
  groups: readonly CalendarGroup[]
  known: boolean
  onOpen: (calendar: Listed) => void
  onDone: () => void
}) {
  const linked = calendarId
    ? groups
        .flatMap((group) => group.calendars)
        .find(
          (c) =>
            c.id === calendarId &&
            c.source.kind === 'subscription' &&
            Boolean(c.abilities?.moderate),
        )
    : undefined
  const handled = useRef<string | null>(null)
  useEffect(() => {
    if (!calendarId || handled.current === calendarId || (!linked && !known)) return
    handled.current = calendarId
    if (linked) onOpen(linked)
    onDone()
  }, [calendarId, linked, known, onOpen, onDone])
}

/** Opens the dialog for a new event when the address asks for it (`create`), once the
 *  calendars are known (`known`); `onDone` takes it out of the address. Where one may
 *  make none (`possible`), nothing opens. */
export function useLinkedCreate({
  asked,
  possible,
  known,
  onOpen,
  onDone,
}: {
  asked: boolean
  possible: boolean
  known: boolean
  onOpen: () => void
  onDone: () => void
}) {
  const handled = useRef(false)
  useEffect(() => {
    if (!asked) handled.current = false
    if (!asked || handled.current || (!possible && !known)) return
    handled.current = true
    if (possible) onOpen()
    onDone()
  }, [asked, possible, known, onOpen, onDone])
}
