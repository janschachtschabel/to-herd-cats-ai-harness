import { isoToZoned, zonedToIso } from '@/features/automations/zoned'
import { addDays, weekday, type Day } from '../dates'

/** The series editor's rule (plan M10 decision 17): a form for the rules people make
 *  (daily, weekly on days, monthly on the start's day or weekday, yearly; ending
 *  never, on a day or after a number of times) and „Eigene Regel“ for every other
 *  one, which is shown and saved unchanged (`text`). Never RDATEs: a series with
 *  them is custom too. The server checks every rule again. */

export const WEEKDAYS = ['MO', 'TU', 'WE', 'TH', 'FR', 'SA', 'SU'] as const
export type Weekday = (typeof WEEKDAYS)[number]
export type RecurrenceKind = 'none' | 'daily' | 'weekly' | 'monthly' | 'yearly' | 'custom'
/** Monthly on the start's day of the month, on its n-th weekday, or its last one. */
export type MonthlyMode = 'day' | 'weekday' | 'last'
export type RecurrenceEnd = 'never' | 'until' | 'count'

export interface Recurrence {
  kind: RecurrenceKind
  interval: number
  weekdays: Weekday[]
  monthly: MonthlyMode
  end: RecurrenceEnd
  /** The last day it may happen on (`end: 'until'`). */
  until: Day
  count: number
  /** A custom rule as stored (null: a series of RDATEs alone). */
  text: string | null
}

/** Where a rule starts: the first occurrence's day (in the event's zone), whether it
 *  is all-day, the zone an `UNTIL` day ends in, and the start's time of day there
 *  (`HH:MM`; what an `UNTIL` instant is read against). */
export interface Anchor {
  day: Day
  allDay: boolean
  zone: string
  time?: string | undefined
}

export const MAX_COUNT = 5000
export const MAX_INTERVAL = 1000

const FREQ: Partial<Record<RecurrenceKind, string>> = {
  daily: 'DAILY',
  weekly: 'WEEKLY',
  monthly: 'MONTHLY',
  yearly: 'YEARLY',
}

export const weekdayOf = (day: Day): Weekday => WEEKDAYS[weekday(day) - 1]!

/** A weekday's name in `locale` (2024-01-01 was a Monday). */
export function weekdayName(day: Weekday, locale: string, width: 'long' | 'short'): string {
  const date = new Date(Date.UTC(2024, 0, 1 + WEEKDAYS.indexOf(day)))
  return new Intl.DateTimeFormat(locale, { weekday: width, timeZone: 'UTC' }).format(date)
}
const dayOfMonth = (day: Day) => Number(day.slice(8, 10))
const monthOf = (day: Day) => Number(day.slice(5, 7))
/** Which of its weekday in the month the day is (1–5). */
export const nthOf = (day: Day) => Math.ceil(dayOfMonth(day) / 7)
const isLastOfMonth = (day: Day) => addDays(day, 7).slice(0, 7) !== day.slice(0, 7)

export function defaultRecurrence(kind: RecurrenceKind, anchor: Anchor): Recurrence {
  return {
    kind,
    interval: 1,
    weekdays: [weekdayOf(anchor.day)],
    monthly: 'day',
    end: 'never',
    until: addDays(anchor.day, 30),
    count: 10,
    text: null,
  }
}

/** The monthly choices the start offers: „the last“ only in a month's last week, and
 *  no fifth weekday (it is the last one; a rule on it alone would skip months, as the
 *  server writes it too: review M10 task 11, RC11-1). */
export function monthlyChoices(anchor: Anchor): MonthlyMode[] {
  if (nthOf(anchor.day) === 5) return ['day', 'last']
  return isLastOfMonth(anchor.day) ? ['day', 'weekday', 'last'] : ['day', 'weekday']
}

/** The monthly choice shown for `mode` at the start: the n-th and the last weekday
 *  stand for each other where the start offers only one of them. */
export function monthlyShown(mode: MonthlyMode, anchor: Anchor): MonthlyMode {
  if (monthlyChoices(anchor).includes(mode)) return mode
  return mode === 'last' ? 'weekday' : 'last'
}

const custom = (rrule: string | null, anchor: Anchor): Recurrence => ({
  ...defaultRecurrence('custom', anchor),
  text: rrule,
})

/** The form for a stored rule and RDATEs; what it cannot show is custom. */
export function parseRecurrence(
  rrule: string | null,
  rdates: readonly string[],
  anchor: Anchor,
): Recurrence {
  if (rdates.length > 0) return custom(rrule, anchor)
  if (!rrule) return defaultRecurrence('none', anchor)
  return fromParts(rrule, anchor) ?? custom(rrule, anchor)
}

function split(rrule: string): Map<string, string> | null {
  const parts = new Map<string, string>()
  for (const item of rrule.replace(/^RRULE:/i, '').split(';')) {
    const [name, value, ...rest] = item.split('=')
    if (!name || !value || rest.length > 0 || parts.has(name.toUpperCase())) return null
    parts.set(name.toUpperCase(), value.toUpperCase())
  }
  return parts
}

const WHOLE = /^[1-9][0-9]{0,3}$/
const UNTIL = /^([0-9]{4})([0-9]{2})([0-9]{2})(T([0-9]{2})([0-9]{2})([0-9]{2})Z)?$/

function fromParts(rrule: string, anchor: Anchor): Recurrence | null {
  const parts = split(rrule)
  if (!parts) return null
  const kind = (Object.keys(FREQ) as RecurrenceKind[]).find((k) => FREQ[k] === parts.get('FREQ'))
  if (!kind) return null
  const form = defaultRecurrence(kind, anchor)
  for (const [name, value] of parts) {
    if (name === 'FREQ') continue
    if (name === 'INTERVAL' && WHOLE.test(value)) form.interval = Number(value)
    else if (name === 'COUNT' && WHOLE.test(value) && !parts.has('UNTIL')) {
      form.end = 'count'
      form.count = Number(value)
    } else if (name === 'UNTIL' && untilDay(value, anchor)) {
      form.end = 'until'
      form.until = untilDay(value, anchor)!
    } else if (!byPart(form, name, value, anchor, parts)) return null
  }
  if (form.end === 'until' && before(parts.get('UNTIL')!, anchor))
    form.until = lastOn(form, anchor, form.until) ?? form.until
  return form
}

/** BYDAY, BYMONTHDAY and BYMONTH as far as the form shows them; false for anything
 *  else. A yearly rule with the start's month (and day) written out, as the server
 *  writes a part split off, is yearly. */
function byPart(
  form: Recurrence,
  name: string,
  value: string,
  anchor: Anchor,
  parts: Map<string, string>,
): boolean {
  const start = weekdayOf(anchor.day)
  if (form.kind === 'yearly' && name === 'BYMONTH') return value === String(monthOf(anchor.day))
  if (form.kind === 'yearly' && name === 'BYMONTHDAY')
    return parts.has('BYMONTH') && value === String(dayOfMonth(anchor.day))
  if (form.kind === 'weekly' && name === 'BYDAY') {
    const days = value.split(',')
    if (!days.every((d): d is Weekday => (WEEKDAYS as readonly string[]).includes(d))) return false
    form.weekdays = sortDays(days)
    return true
  }
  if (form.kind === 'monthly' && name === 'BYMONTHDAY') {
    return value === String(dayOfMonth(anchor.day))
  }
  if (form.kind === 'monthly' && name === 'BYDAY') {
    if (value === `${nthOf(anchor.day)}${start}` && nthOf(anchor.day) < 5) form.monthly = 'weekday'
    else if (value === `-1${start}` && isLastOfMonth(anchor.day)) form.monthly = 'last'
    else return false
    return true
  }
  return false
}

/** An `UNTIL` instant read in the zone (null: a date, or an all-day series). */
function untilWall(value: string, anchor: Anchor): { date: Day; time: string } | null {
  const match = UNTIL.exec(value)
  if (!match?.[4] || anchor.allDay) return null
  const day = `${match[1]}-${match[2]}-${match[3]}`
  return isoToZoned(`${day}T${match[5]}:${match[6]}:${match[7]}Z`, anchor.zone)
}

/** Whether an `UNTIL` instant falls before the start's time of day, so its own day
 *  holds no occurrence (a part split off ends one second before the split). */
const before = (value: string, anchor: Anchor) => {
  const wall = untilWall(value, anchor)
  return Boolean(wall && anchor.time && wall.time < anchor.time)
}

/** The last day an occurrence can start on: an `UNTIL` date, or an instant's day in
 *  the zone, the day before when it falls before the start's time of day. */
function untilDay(value: string, anchor: Anchor): Day | null {
  const match = UNTIL.exec(value)
  if (!match) return null
  const wall = untilWall(value, anchor)
  if (!wall) return `${match[1]}-${match[2]}-${match[3]}`
  return before(value, anchor) ? addDays(wall.date, -1) : wall.date
}

const LOOK_BACK = 4000
const monthsBetween = (from: Day, to: Day) =>
  (Number(to.slice(0, 4)) - Number(from.slice(0, 4))) * 12 + monthOf(to) - monthOf(from)
const mondayOf = (day: Day) => addDays(day, 1 - weekday(day))
const daysApart = (from: Day, to: Day) =>
  Math.round((Date.parse(to) - Date.parse(from)) / 86_400_000)

/** The rule's last occurrence on or before `bound` and not before the anchor (an
 *  occurrence), as the form describes it; null when none is near. What a part split
 *  off shows as its last day: the occurrence before the split (review M10 task 11,
 *  R11-1). */
function lastOn(form: Recurrence, anchor: Anchor, bound: Day): Day | null {
  const names = (day: Day): boolean => {
    const months = monthsBetween(anchor.day, day)
    if (form.kind === 'daily') return daysApart(anchor.day, day) % form.interval === 0
    if (form.kind === 'weekly')
      return (
        form.weekdays.includes(weekdayOf(day)) &&
        (daysApart(mondayOf(anchor.day), mondayOf(day)) / 7) % form.interval === 0
      )
    if (months % form.interval !== 0) return false
    if (form.kind === 'yearly') return day.slice(5) === anchor.day.slice(5)
    if (form.monthly === 'day') return dayOfMonth(day) === dayOfMonth(anchor.day)
    if (weekdayOf(day) !== weekdayOf(anchor.day)) return false
    return form.monthly === 'last' ? isLastOfMonth(day) : nthOf(day) === nthOf(anchor.day)
  }
  for (let day = bound, n = 0; day >= anchor.day && n < LOOK_BACK; day = addDays(day, -1), n++)
    if (names(day)) return day
  return null
}

const sortDays = (days: readonly Weekday[]): Weekday[] =>
  [...new Set(days)].sort((a, b) => WEEKDAYS.indexOf(a) - WEEKDAYS.indexOf(b))

/** The rule text the form stands for (canonical order, as the server writes it), a
 *  custom rule as it was, or null for none. */
export function writeRecurrence(form: Recurrence, anchor: Anchor): string | null {
  if (form.kind === 'custom') return form.text
  const freq = FREQ[form.kind]
  if (!freq) return null
  const parts = [`FREQ=${freq}`]
  if (form.end === 'until') parts.push(`UNTIL=${untilText(form.until, anchor)}`)
  if (form.end === 'count') parts.push(`COUNT=${form.count}`)
  if (form.interval !== 1) parts.push(`INTERVAL=${form.interval}`)
  if (form.kind === 'weekly') parts.push(`BYDAY=${sortDays(form.weekdays).join(',')}`)
  if (form.kind === 'monthly') {
    const start = weekdayOf(anchor.day)
    if (form.monthly === 'day') parts.push(`BYMONTHDAY=${dayOfMonth(anchor.day)}`)
    // „The last“ only while the start is in its month's last week, else its n-th; a
    // fifth is the last.
    else if (monthlyShown(form.monthly, anchor) === 'last') parts.push(`BYDAY=-1${start}`)
    else parts.push(`BYDAY=${nthOf(anchor.day)}${start}`)
  }
  return parts.join(';')
}

/** An all-day series ends on a date; one with a time at the end of the day in its
 *  zone, as an instant in UTC (RFC 5545 3.3.10). */
function untilText(day: Day, anchor: Anchor): string {
  if (anchor.allDay) return day.replaceAll('-', '')
  const next = zonedToIso(addDays(day, 1), '00:00', anchor.zone)
  const end = next ? new Date(Date.parse(next) - 1000).toISOString() : `${day}T23:59:59.000Z`
  return `${end.slice(0, 10).replaceAll('-', '')}T${end.slice(11, 19).replaceAll(':', '')}Z`
}

/** Whether the form now stands for another rule than at the start: only then is the
 *  rule sent (a custom rule or a stored text the form writes otherwise stays). */
export function ruleChanged(
  initial: Recurrence,
  current: Recurrence,
  initialAnchor: Anchor,
  currentAnchor: Anchor,
): boolean {
  // Leaving a custom series is a change even where both write the same text (its
  // RDATEs go; a series of RDATEs alone has no text).
  if (initial.kind === 'custom' || current.kind === 'custom')
    return initial.kind !== current.kind || initial.text !== current.text
  return writeRecurrence(initial, initialAnchor) !== writeRecurrence(current, currentAnchor)
}
