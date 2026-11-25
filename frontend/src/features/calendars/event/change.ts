import { isoToZoned } from '@/features/automations/zoned'
import type { Schemas } from '@/lib/api'
import { ruleChanged, writeRecurrence } from '../recurrence/rrule'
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
 *  wall time for `this`/`following`, and the row whose times `all` moves. */
export interface Target {
  eventId: string
  version: number
  scope: Scope
  occurrence?: string | undefined
  base: StoredEvent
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
    }
  }
  if (choice === 'all')
    return { eventId: event.id, version: event.version, scope: 'all', base: event }
  return {
    eventId: event.id,
    version: event.version,
    scope: choice,
    occurrence: occurrence ?? undefined,
    base: event,
  }
}

/** The base row's start as a wall clock in its zone (all-day: its first day). */
function baseWall(base: StoredEvent): number {
  if (base.all_day) return Date.parse(`${base.first_day ?? base.starts_at.slice(0, 10)}T00:00:00Z`)
  const wall = isoToZoned(base.starts_at, base.time_zone ?? 'UTC')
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

/** Whether the form now stands for another rule. Both are read at the opened
 *  occurrence (its day matches the rule), so moving it alone is no new rule. */
export function ruleIsNew(initial: EventValues, values: EventValues): boolean {
  const anchor = anchorOf(initial)
  const now = { ...anchor, allDay: values.allDay, zone: anchorOf(values).zone }
  return ruleChanged(initial.recurrence, values.recurrence, anchor, now)
}

type Body = Schemas['EventUpdate']

/** The PATCH body for `target`: the version read and only what changed (null:
 *  nothing). With `all`, the times move the base row (the series' first occurrence) by
 *  as much as the opened occurrence moved; otherwise they are the occurrence's. A
 *  rule is sent only when the form stands for another one, so a custom rule stays. */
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
      ? baseWall(target.base) + (startWall(values) - startWall(initial))
      : startWall(values)
  if (timesChanged(initial, values)) {
    Object.assign(body, boundsAt(values, start))
    if (initial.allDay !== values.allDay) body.all_day = values.allDay
    if (!values.allDay && (initial.allDay || initial.zone !== values.zone))
      body.time_zone = values.zone
  }
  if (ruleIsNew(initial, values)) {
    // `all` keeps the series' first day as DTSTART: the rule starts from it.
    const anchor = { ...anchorOf(values), day: new Date(start).toISOString().slice(0, 10) }
    body.rrule = writeRecurrence(values.recurrence, anchor)
    // A custom series may hold RDATEs, which the form never shows: leaving it drops them.
    if (initial.recurrence.kind === 'custom') body.rdates = []
  }
  return Object.keys(body).length > 1 ? body : null
}
