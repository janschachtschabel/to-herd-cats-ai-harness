import { isZone, isoToZoned } from '@/features/automations/zoned'
import type { Schemas } from '@/lib/api'
import { addDays, type Day } from '../dates'
import { ruleChanged, WEEKDAYS, type Weekday, writeRecurrence } from '../recurrence/rrule'
import { anchorOf, boundsAt, endWall, startWall, type EventValues, type StoredEvent } from './form'

/** What a change or a delete reaches (plan M10 task 3b): only the opened occurrence,
 *  it and the following ones, or the whole series. */
export type Choice = 'this' | 'following' | 'all'
export type EventKind = 'single' | 'series' | 'override'
export type Scope = Schemas['Scope']

/** A single event, a series, or an override (one occurrence of a series changed on
 *  its own, a row with `series_id`). */
export function kindOf(event: StoredEvent): EventKind {
  if (event.series_id) return 'override'
  return event.rrule || event.rdates.length > 0 ? 'series' : 'single'
}

export function choicesFor(kind: EventKind): Choice[] {
  return kind === 'single' ? ['all'] : ['this', 'following', 'all']
}

/** Where a request goes: the row, its version, the API's scope, the occurrence's
 *  wall time for `this`/`following`, the row whose times `all` moves, and the day the
 *  form read the rule at (the opened occurrence's; an override's: the one it stands
 *  for). */
export interface Target {
  eventId: string
  version: number
  scope: Scope
  occurrence?: string | undefined
  base: StoredEvent
  ruleDay?: Day | undefined
}

/** The opened row, its series (an override's, loaded beside it) and the opened
 *  occurrence's `recurrence_id` (from the window; an override names its own). */
export interface Opened {
  event: StoredEvent
  series: StoredEvent | null
  occurrence: string | null
}

/** An override is one occurrence already: „nur dieser“ changes its row, the others go
 *  to its series from the occurrence it stands for. */
export function targetOf(choice: Choice, { event, series, occurrence }: Opened): Target {
  if (event.series_id) {
    if (choice === 'this' || !series)
      return { eventId: event.id, version: event.version, scope: 'all', base: event }
    return {
      eventId: series.id,
      version: series.version,
      scope: choice,
      occurrence: choice === 'following' ? (event.recurrence_id ?? undefined) : undefined,
      base: series,
      ruleDay: event.recurrence_id?.slice(0, 10),
    }
  }
  const ruleDay = occurrence?.slice(0, 10)
  if (choice === 'all')
    return { eventId: event.id, version: event.version, scope: 'all', base: event, ruleDay }
  return {
    eventId: event.id,
    version: event.version,
    scope: choice,
    occurrence: occurrence ?? undefined,
    base: event,
    ruleDay,
  }
}

/** The base row's start as a wall clock in its zone (all-day: its first day); in
 *  `read`, the zone the form read its times in, when this browser does not know it. */
function baseWall(base: StoredEvent, read: string): number {
  if (base.all_day) return Date.parse(`${base.first_day ?? base.starts_at.slice(0, 10)}T00:00:00Z`)
  const zone = base.time_zone ?? 'UTC'
  const wall = isoToZoned(base.starts_at, isZone(zone) ? zone : read)
  return Date.parse(`${wall.date}T${wall.time}:00Z`)
}

function timesChanged(initial: EventValues, values: EventValues): boolean {
  if (initial.allDay !== values.allDay) return true
  return (
    startWall(initial) !== startWall(values) ||
    endWall(initial) !== endWall(values) ||
    (!values.allDay && initial.zone !== values.zone)
  )
}

/** Whether the change moves times or sets another rule: what `all` may drop
 *  (overrides and deleted occurrences that no longer fit; `dry_run` counts them). */
export function reshapes(initial: EventValues, values: EventValues): boolean {
  return timesChanged(initial, values) || ruleIsNew(initial, values)
}

/** Whether one set another rule in the form. Both are read at one anchor, so moving
 *  the start, another zone or all-day alone is no new rule (one occurrence may move;
 *  a change of the whole series moves its rule along, `ruleOf`). */
export function ruleIsNew(initial: EventValues, values: EventValues): boolean {
  const anchor = anchorOf(initial)
  return ruleChanged(initial.recurrence, values.recurrence, anchor, anchor)
}

type Body = Schemas['EventUpdate']

/** The PATCH body for `target`: the version read and only what changed (null:
 *  nothing). With `all`, the times move the base row (the series' first occurrence) by
 *  as much as the opened occurrence moved; otherwise they are the occurrence's. The
 *  rule as `ruleOf` says. */
export function changeOf(initial: EventValues, values: EventValues, target: Target): Body | null {
  const body: Body = { version: target.version }
  const text = (name: 'title' | 'location', key: keyof Body) => {
    if (initial[name].trim() !== values[name].trim())
      Object.assign(body, { [key]: values[name].trim() })
  }
  text('title', 'title')
  text('location', 'location')
  if (initial.description !== values.description) body.description = values.description
  if (initial.status !== values.status) body.status = values.status
  if (initial.busy !== values.busy) body.busy = values.busy
  if (initial.private !== values.private) body.visibility = values.private ? 'private' : 'default'
  const start =
    target.scope === 'all'
      ? baseWall(target.base, initial.zone) + (startWall(values) - startWall(initial))
      : startWall(values)
  if (timesChanged(initial, values)) {
    Object.assign(body, boundsAt(values, start))
    if (initial.allDay !== values.allDay) body.all_day = values.allDay
    if (!values.allDay && (initial.allDay || initial.zone !== values.zone))
      body.time_zone = values.zone
  }
  Object.assign(body, ruleOf(initial, values, target, start))
  return Object.keys(body).length > 1 ? body : null
}

const DAY_MS = 86_400_000
const dayOfWall = (wall: number): Day => new Date(wall).toISOString().slice(0, 10)
const daysBetween = (from: Day, to: Day) => Math.round((Date.parse(to) - Date.parse(from)) / DAY_MS)
const sameDays = (a: readonly Weekday[], b: readonly Weekday[]) =>
  a.length === b.length && a.every((day, i) => day === b[i])
const shiftDay = (day: Weekday, days: number): Weekday =>
  WEEKDAYS[(((WEEKDAYS.indexOf(day) + days) % 7) + 7) % 7]!

/** The rule a change of the series sends (none for one occurrence or an override's
 *  own row): only one the person set in the form. A rule left as it was is not sent
 *  even where the start moves: the server moves it with the start (its weekdays, day
 *  of the month and last day; a counted part split off keeps the rest of its count;
 *  review M10 task 11, R11-6). A rule one set moves with the start likewise: weekdays
 *  and the last day by as many days as the opened occurrence moved, unless one chose
 *  them; a month's day or weekday is read from the moved start (`all`: the series'
 *  first occurrence; `following`: the new part's), but one the form read stays when
 *  the start keeps its day (R11-7). A custom rule is kept as stored; leaving
 *  it also drops its RDATEs, which the form never shows. */
function ruleOf(
  initial: EventValues,
  values: EventValues,
  target: Target,
  start: number,
): Pick<Body, 'rrule' | 'rdates'> {
  if (target.scope === 'this' || target.base.series_id) return {}
  const was = initial.recurrence
  const now = values.recurrence
  // All-day on or off sends the rule in the new kind (its end as a date or an
  // instant; RC11-2); the server moves a rule it is not sent the same way.
  const kindChanged = initial.allDay !== values.allDay && now.kind !== 'none'
  if (now.kind === 'custom' || (!ruleIsNew(initial, values) && !kindChanged)) return {}
  const from =
    target.scope === 'all'
      ? dayOfWall(baseWall(target.base, initial.zone))
      : (target.occurrence?.slice(0, 10) ?? initial.startDate)
  const to =
    target.scope === 'all'
      ? dayOfWall(start)
      : addDays(from, daysBetween(initial.startDate, values.startDate))
  const shift = daysBetween(from, to)
  const moved = { ...now }
  if (sameDays(now.weekdays, was.weekdays))
    moved.weekdays = now.weekdays.map((day) => shiftDay(day, shift))
  if (now.until === was.until) moved.until = addDays(now.until, shift)
  // A month's day or weekday the form read stays where the start keeps its day.
  const keeps = shift === 0 && was.kind === now.kind && was.monthly === now.monthly
  const day = keeps ? (target.ruleDay ?? initial.startDate) : to
  const rrule = writeRecurrence(moved, { ...anchorOf(values), day })
  return was.kind === 'custom' ? { rrule, rdates: [] } : { rrule }
}
