import { useEffect, useMemo, useRef } from 'react'
import type { CalendarGroup } from './CalendarList'
import { kindOf } from './event/change'
import type { StoredEvent } from './event/form'
import { useEvent } from './event/queries'
import type { Occurrence } from './queries'

/** The occurrence `event` names in the window: the one starting at `at` when given,
 *  else its first. */
function linkedIn(items: readonly Occurrence[], eventId: string, at: string | undefined) {
  const own = items.filter((o) => o.event_id === eventId)
  if (!at) return own[0]
  return own.find((o) => Date.parse(o.start) === Date.parse(at))
}

/** An occurrence made from the stored row, where the window does not hold it: a single
 *  event or an override as it is; a series has no recurrence id here, so the look at
 *  it finds no such occurrence and says so (M10a-C-1). */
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

/** Opens the event the address names (`event`, `occurrence`; review M10a-C-8) once
 *  the window could hold it (`settled`): from the window, else from its stored row;
 *  then `onDone` takes both out of the address. */
export function useLinkedEvent({
  eventId,
  at,
  items,
  settled,
  onOpen,
  onDone,
}: {
  eventId: string | undefined
  at: string | undefined
  items: readonly Occurrence[]
  settled: boolean
  onOpen: (occurrence: Occurrence) => void
  onDone: () => void
}) {
  const match = useMemo(
    () => (eventId ? linkedIn(items, eventId, at) : undefined),
    [items, eventId, at],
  )
  const stored = useEvent(eventId && settled && !match ? eventId : null)
  const opening = useMemo(() => {
    if (!eventId || !settled) return null
    if (match) return match
    if (stored.data) return occurrenceOf(stored.data, at)
    return stored.isError ? unread(eventId) : null
  }, [eventId, settled, match, stored.data, stored.isError, at])
  // Once per address: the page takes it out of the address right after.
  const handled = useRef<Occurrence | null>(null)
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
