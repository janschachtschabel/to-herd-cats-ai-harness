import { isZone, isoToZoned, zonedToIso } from '@/features/automations/zoned'
import type { Schemas } from '@/lib/api'
import { addDays, type Day } from '../dates'
import {
  type Anchor,
  defaultRecurrence,
  MAX_COUNT,
  MAX_INTERVAL,
  monthlyShown,
  parseRecurrence,
  type Recurrence,
  writeRecurrence,
  weekdayOf,
} from '../recurrence/rrule'

export type StoredEvent = Schemas['EventOut']
export type EventStatus = Schemas['EventStatus']

/** What the event dialog edits: wall days and times in the event's zone (an all-day
 *  event: its first and last day, no zone), its texts and marks, and the rule. */
export interface EventValues {
  calendarId: string
  title: string
  allDay: boolean
  startDate: Day
  startTime: string
  endDate: Day
  endTime: string
  zone: string
  location: string
  description: string
  status: EventStatus
  private: boolean
  busy: boolean
  recurrence: Recurrence
  /** A stored event's instants as opened: they tell which of a time the clock shows
   *  twice the fields mean, while the fields still show them (M10a-C-5). */
  loaded?: { start: string; end: string } | undefined
}

const DAY_MS = 86_400_000

/** A new event on `day`, 09:00–10:00 in `zone`, not repeating. */
export function newValues({
  calendarId,
  day,
  zone,
}: {
  calendarId: string
  day: Day
  zone: string
}): EventValues {
  const values: EventValues = {
    calendarId,
    title: '',
    allDay: false,
    startDate: day,
    startTime: '09:00',
    endDate: day,
    endTime: '10:00',
    zone,
    location: '',
    description: '',
    status: 'confirmed',
    private: false,
    busy: true,
    recurrence: defaultRecurrence('none', { day, allDay: false, zone }),
  }
  return values
}

/** The form of a stored event at the opened occurrence (`at`; null: its own times).
 *  `rules` is the row whose rule the form shows: the series of an override. */
export function valuesOf(
  event: StoredEvent,
  at: { start: string; end: string } | null,
  rules: StoredEvent,
  viewerZone: string,
): EventValues {
  const start = at?.start ?? event.starts_at
  const end = at?.end ?? event.ends_at
  // A zone this browser does not know (the server's tzdata may be newer) is read in
  // the viewer's zone; the form says so (`unknownZone`) and sends no zone unless one
  // is chosen (R12a-7).
  const stored = event.time_zone ?? rules.time_zone ?? viewerZone
  const zone = isZone(stored) ? stored : viewerZone
  const times = event.all_day
    ? {
        startDate: start.slice(0, 10),
        startTime: '09:00',
        endDate: addDays(end.slice(0, 10), -1),
        endTime: '10:00',
      }
    : (() => {
        const from = isoToZoned(start, zone)
        const to = isoToZoned(end, zone)
        return { startDate: from.date, startTime: from.time, endDate: to.date, endTime: to.time }
      })()
  const values: EventValues = {
    calendarId: event.calendar_id,
    title: event.title ?? '',
    allDay: event.all_day,
    ...times,
    zone,
    location: event.location ?? '',
    description: event.description ?? '',
    status: event.status,
    private: event.visibility === 'private',
    busy: event.busy,
    recurrence: defaultRecurrence('none', { day: times.startDate, allDay: false, zone }),
    loaded: event.all_day ? undefined : { start, end },
  }
  values.recurrence = parseRecurrence(rules.rrule, rules.rdates, ruleAnchor(event, values))
  return values
}

/** The event's stored zone when this browser does not know it (the form shows its
 *  times in the viewer's zone then); null when it does. */
export function unknownZone(event: StoredEvent, rules: StoredEvent): string | null {
  const stored = event.time_zone ?? rules.time_zone
  return stored && !isZone(stored) ? stored : null
}

/** Where the form reads the rule: the form's start, but for an override the
 *  occurrence it stands for (its own day may have moved off the rule). */
export function ruleAnchor(event: StoredEvent, values: EventValues): Anchor {
  const anchor = anchorOf(values)
  if (!event.series_id || !event.recurrence_id) return anchor
  const day = event.recurrence_id.slice(0, 10)
  return anchor.allDay
    ? { ...anchor, day }
    : { ...anchor, day, time: event.recurrence_id.slice(11, 16) }
}

/** Where the form's rule starts: its first day, in the event's zone. */
export function anchorOf(values: EventValues): Anchor {
  if (values.allDay) return { day: values.startDate, allDay: true, zone: 'UTC' }
  return { day: values.startDate, allDay: false, zone: values.zone, time: values.startTime }
}

const wallOf = (day: Day, time: string) => Date.parse(`${day}T${time}:00Z`)

/** The start as a wall clock read as if UTC (ms): what moving compares. */
export function startWall(values: EventValues): number {
  return wallOf(values.startDate, values.allDay ? '00:00' : values.startTime)
}

/** The end likewise; an all-day event ends at the start of the day after its last. */
export function endWall(values: EventValues): number {
  return values.allDay
    ? wallOf(values.endDate, '00:00') + DAY_MS
    : wallOf(values.endDate, values.endTime)
}

/** The start moved (`patch`: its day or time): the end keeps the length, and (with
 *  `follow`, making an event) a weekly rule on just the start's weekday follows it
 *  and „the last“ weekday of the month becomes the n-th outside the last week (the
 *  n-th the last on a fifth weekday); a stored series' rule stays, so moving one occurrence is no new rule (a change of
 *  the whole series moves its rule along, `change.ts`). An unfinished time moves
 *  nothing else. */
export function moveStart(
  values: EventValues,
  patch: Partial<Pick<EventValues, 'startDate' | 'startTime'>>,
  { follow = true }: { follow?: boolean } = {},
): EventValues {
  const next = { ...values, ...patch }
  const before = startWall(values)
  const after = startWall(next)
  if (Number.isNaN(before) || Number.isNaN(after)) return next
  const end = endWall(values) + (after - before)
  if (!Number.isNaN(end)) {
    next.endDate = dayOfWall(values.allDay ? end - DAY_MS : end)
    if (!values.allDay) next.endTime = timeOfWall(end)
  }
  const rule = values.recurrence
  if (
    follow &&
    rule.kind === 'weekly' &&
    rule.weekdays.length === 1 &&
    rule.weekdays[0] === weekdayOf(values.startDate)
  )
    next.recurrence = { ...rule, weekdays: [weekdayOf(next.startDate)] }
  if (
    follow &&
    rule.kind === 'monthly' &&
    rule.monthly !== monthlyShown(rule.monthly, anchorOf(next))
  )
    next.recurrence = { ...rule, monthly: monthlyShown(rule.monthly, anchorOf(next)) }
  return next
}

/** All-day on or off: an all-day event is free by default, one with a time busy;
 *  a mark one chose against the default stays. */
export function toggleAllDay(values: EventValues, allDay: boolean): EventValues {
  const busy = values.busy === !values.allDay ? !allDay : values.busy
  return { ...values, allDay, busy }
}

const dayOfWall = (wall: number): Day => new Date(wall).toISOString().slice(0, 10)
const timeOfWall = (wall: number) => new Date(wall).toISOString().slice(11, 16)

/** The instant the form's start or end means: the opened one while its fields still
 *  show it (the clock may show that time twice), else the wall time read in the zone
 *  (the first of a doubled one, as the API reads it). Null while incomplete. */
export function instantOf(values: EventValues, which: 'start' | 'end'): string | null {
  const [date, time] =
    which === 'start' ? [values.startDate, values.startTime] : [values.endDate, values.endTime]
  const held = values.loaded?.[which]
  if (held && isZone(values.zone)) {
    const wall = isoToZoned(held, values.zone)
    if (wall.date === date && wall.time === time) return new Date(held).toISOString()
  }
  return zonedToIso(date, time, values.zone)
}

/** The event's bounds for the API from a start wall clock and the form's length:
 *  an all-day event's days, or instants in the form's zone (null while incomplete);
 *  an end the form still shows as opened keeps its instant. */
export function boundsAt(values: EventValues, start: number) {
  const end = start + (endWall(values) - startWall(values))
  if (values.allDay) return { first_day: dayOfWall(start), last_day: dayOfWall(end - DAY_MS) }
  const at = (wall: number, which: 'start' | 'end', own: number) =>
    wall === own
      ? instantOf(values, which)
      : zonedToIso(dayOfWall(wall), timeOfWall(wall), values.zone)
  return {
    starts_at: at(start, 'start', startWall(values)),
    ends_at: at(end, 'end', endWall(values)),
  }
}

/** The body that makes the event (`POST /api/calendars/{id}/events`). */
export function createBody(values: EventValues): Schemas['EventCreate'] {
  const bounds = boundsAt(values, startWall(values))
  return {
    title: values.title.trim(),
    description: values.description,
    location: values.location.trim(),
    all_day: values.allDay,
    ...bounds,
    ...(values.allDay ? {} : { time_zone: values.zone }),
    rrule: writeRecurrence(values.recurrence, anchorOf(values)),
    status: values.status,
    visibility: values.private ? 'private' : 'default',
    busy: values.busy,
  }
}

/** Whether the end comes after the start as instants (not wall times: on the day the
 *  clocks go back, 02:30 to 02:30 may be an hour). */
function endsAfterStart(values: EventValues): boolean {
  const start = instantOf(values, 'start')
  const end = instantOf(values, 'end')
  return start !== null && end !== null && Date.parse(end) > Date.parse(start)
}

export type Problem =
  | 'startMissing'
  | 'endMissing'
  | 'endBeforeStart'
  | 'weekdaysMissing'
  | 'intervalRange'
  | 'countRange'
  | 'untilBeforeStart'

/** What the form checks itself beyond the body's schema (the server checks again),
 *  by the field it belongs to. */
export function problemsOf(values: EventValues): Partial<Record<keyof EventValues, Problem>> {
  const problems: Partial<Record<keyof EventValues, Problem>> = {}
  const known = (day: Day, time: string) =>
    /^\d{4}-\d{2}-\d{2}$/.test(day) &&
    (values.allDay || zonedToIso(day, time, values.zone) !== null)
  if (!known(values.startDate, values.startTime)) problems.startDate = 'startMissing'
  else if (!known(values.endDate, values.endTime)) problems.endDate = 'endMissing'
  else if (values.allDay ? endWall(values) <= startWall(values) : !endsAfterStart(values))
    problems.endDate = 'endBeforeStart'
  const rule = values.recurrence
  if (rule.kind === 'weekly' && rule.weekdays.length === 0) problems.recurrence = 'weekdaysMissing'
  else if (rule.kind !== 'none' && rule.kind !== 'custom') {
    if (!Number.isInteger(rule.interval) || rule.interval < 1 || rule.interval > MAX_INTERVAL)
      problems.recurrence = 'intervalRange'
    else if (
      rule.end === 'count' &&
      (!Number.isInteger(rule.count) || rule.count < 1 || rule.count > MAX_COUNT)
    )
      problems.recurrence = 'countRange'
    else if (rule.end === 'until' && (!rule.until || rule.until < values.startDate))
      problems.recurrence = 'untilBeforeStart'
  }
  return problems
}
