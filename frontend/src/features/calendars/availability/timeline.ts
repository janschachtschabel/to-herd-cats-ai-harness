import { isZone, isoToZoned, viewerZone, zonedToIso } from '@/features/automations/zoned'
import { addDays, dayStart, type Day } from '../dates'
import { endWall, moveStart, startWall, toggleAllDay, type EventValues } from '../event/form'

/** Two instants (ISO): a busy time or a free slot, never anything else. */
export interface Interval {
  start: string
  end: string
}

/** A bar's place on the day, in percent of its width. */
export interface Bar {
  left: number
  width: number
}

const ms = (iso: string) => Date.parse(iso)

/** The busy spans on the day `[from, to)` as bars, cut at its bounds. */
export function barsOn(spans: readonly Interval[], from: string, to: string): Bar[] {
  const start = ms(from)
  const length = ms(to) - start
  return spans.flatMap((span) => {
    const a = Math.max(ms(span.start), start)
    const b = Math.min(ms(span.end), start + length)
    if (b <= a) return []
    return [{ left: ((a - start) / length) * 100, width: ((b - a) / length) * 100 }]
  })
}

/** Whether any span shares a moment with `interval` (touching ends do not). */
export function overlapsAny(spans: readonly Interval[], interval: Interval): boolean {
  return spans.some((s) => ms(s.start) < ms(interval.end) && ms(interval.start) < ms(s.end))
}

/** The form with a picked slot's times in its own zone (one this browser does not
 *  know: the browser's, R12a-7) and the slot's length: an
 *  all-day event becomes one with times; with `follow` a rule on the start's weekday
 *  follows it, as moving the start does (`form.moveStart`). */
export function pickInterval(
  values: EventValues,
  slot: Interval,
  { follow }: { follow: boolean },
): EventValues {
  const known = isZone(values.zone) ? values : { ...values, zone: viewerZone() }
  const timed = known.allDay ? toggleAllDay(known, false) : known
  const from = isoToZoned(slot.start, timed.zone)
  const to = isoToZoned(slot.end, timed.zone)
  const moved = moveStart(timed, { startDate: from.date, startTime: from.time }, { follow })
  return { ...moved, endDate: to.date, endTime: to.time }
}

/** The search's duration first offered: the event's own length where it is a whole
 *  number of 5 minutes up to a day, else an hour. */
export function defaultDuration(values: EventValues): number {
  if (values.allDay) return 60
  const minutes = (endWall(values) - startWall(values)) / 60_000
  return Number.isInteger(minutes) && minutes > 0 && minutes <= 1440 && minutes % 5 === 0
    ? minutes
    : 60
}

export interface SlotSearch {
  /** Minutes; a multiple of 5, from 5 to 1,440. */
  duration: number
  first: Day
  last: Day
  /** Working hours as wall times (`HH:MM`) of `zone`. */
  from: string
  to: string
  zone: string
}

/** The longest question the API takes (62 days). */
export const MAX_SPAN_MS = 62 * 86_400_000

/** The search's bounds: from the first day's start to the start of the day after the
 *  last, in its zone. */
export function searchWindow(search: Pick<SlotSearch, 'first' | 'last' | 'zone'>) {
  return {
    start: dayStart(search.first, search.zone),
    end: dayStart(addDays(search.last, 1), search.zone),
  }
}

/** What the server would refuse in a search, as its code (null: none). */
export function searchProblem(search: SlotSearch): string | null {
  const { duration } = search
  if (!Number.isInteger(duration) || duration < 5 || duration > 1440 || duration % 5 !== 0)
    return 'calendar.invalid_duration'
  if (!/^\d{4}-\d{2}-\d{2}$/.test(search.first) || !/^\d{4}-\d{2}-\d{2}$/.test(search.last))
    return 'calendar.invalid_window'
  if (search.last < search.first) return 'calendar.invalid_window'
  const window = searchWindow(search)
  if (ms(window.end) - ms(window.start) > MAX_SPAN_MS) return 'calendar.window_too_long'
  if (
    !/^\d{2}:\d{2}$/.test(search.from) ||
    !/^\d{2}:\d{2}$/.test(search.to) ||
    search.to <= search.from
  )
    return 'calendar.invalid_working_hours'
  return null
}

/** The event's span as the form holds it (an all-day one: its days in the form's
 *  zone); null while its times are incomplete. */
export function eventInterval(values: EventValues): Interval | null {
  if (values.allDay) {
    // A last day before the first is no time (the form refuses it on saving).
    if (!values.startDate || !values.endDate || values.endDate < values.startDate) return null
    return searchWindow({ first: values.startDate, last: values.endDate, zone: values.zone })
  }
  const start = zonedToIso(values.startDate, values.startTime, values.zone)
  const end = zonedToIso(values.endDate, values.endTime, values.zone)
  return start && end && start < end ? { start, end } : null
}

/** The hour scale's marks for `day` in `zone`: each wall hour where it lies on the
 *  day's real length (23 or 25 hours on a clock change), in percent. */
export function hourMarks(day: Day, zone: string, hours: readonly number[] = [0, 6, 12, 18, 24]) {
  const span = searchWindow({ first: day, last: day, zone })
  const start = ms(span.start)
  const length = ms(span.end) - start
  return hours.map((hour) => {
    const at =
      hour === 24
        ? span.end
        : (zonedToIso(day, `${String(hour).padStart(2, '0')}:00`, zone) ?? span.start)
    return { hour, left: ((ms(at) - start) / length) * 100 }
  })
}
