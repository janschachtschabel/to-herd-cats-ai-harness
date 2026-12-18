import type { TFunction } from 'i18next'
import { isoToZoned, knownZone } from '@/features/automations/zoned'
import { formatDateTime, formatDay } from '@/lib/format'

/** One part of a kept version (`calendar_sync/canonical.kept`), as plain data. */
export type Part = Record<string, unknown>

export const str = (value: unknown): string | null =>
  typeof value === 'string' && value !== '' ? value : null
export const num = (value: unknown): number => (typeof value === 'number' ? value : 0)

/** A wall time (no zone) as written, in the reader's language. */
export function wall(value: string, lang: string, dateOnly: boolean): string {
  if (dateOnly) return formatDay(value.slice(0, 10), lang)
  return formatDateTime(`${value.slice(0, 19)}Z`, lang, 'UTC')
}

function wallTime(ms: number, lang: string): string {
  return new Intl.DateTimeFormat(lang, {
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'UTC',
  }).format(new Date(ms))
}

/** A changed occurrence's name: its recurrence id, a wall time the API always writes
 *  with a time (`isoformat`), so an all-day series' occurrence (or a single all-day
 *  row's, whose part has a `day`) is named by its day. */
export function occurrenceName(id: string, series: Part, part: Part, lang: string): string {
  const dateOnly =
    series.all_day === true ||
    (series.all_day !== false && typeof part.day === 'string' && id.endsWith('T00:00:00'))
  return wall(id, lang, dateOnly)
}

/** When a part takes place, in the reader's `zone` for an instant; a series from its
 *  first occurrence, a timed one with that occurrence's end. */
export function whenOf(part: Part, lang: string, zone: string, t: TFunction): string {
  const at = str(part.at)
  if (at) {
    const end = new Date(Date.parse(at) + num(part.seconds) * 1000).toISOString()
    return `${formatDateTime(at, lang, zone)} – ${formatDateTime(end, lang, zone)}`
  }
  const day = str(part.day)
  if (day) {
    const days = Math.max(1, num(part.days))
    if (days === 1) return formatDay(day, lang)
    const last = new Date(Date.parse(`${day}T00:00:00Z`) + (days - 1) * 86_400_000)
    return `${formatDay(day, lang)} – ${formatDay(last.toISOString().slice(0, 10), lang)}`
  }
  const start = str(part.start)
  if (!start) return ''
  if (part.all_day === true)
    return t('calendar.conflicts.seriesFrom', { when: wall(start, lang, true) })
  const first = Date.parse(`${start.slice(0, 19)}Z`)
  const endMs = first + num(part.seconds) * 1000
  const sameDay = new Date(endMs).toISOString().slice(0, 10) === start.slice(0, 10)
  const end = sameDay
    ? wallTime(endMs, lang)
    : formatDateTime(new Date(endMs).toISOString(), lang, 'UTC')
  const zoneName = str(part.zone)
  return zoneName
    ? t('calendar.conflicts.seriesSpanZoned', {
        when: wall(start, lang, false),
        end,
        zone: zoneName,
      })
    : t('calendar.conflicts.seriesSpan', { when: wall(start, lang, false), end })
}

/** Whether an occurrence took place elsewhere in time than the series puts it: its
 *  start (in the series' zone) is not its recurrence id, or its length differs. */
export function moved(id: string, series: Part, part: Part): boolean {
  const at = str(part.at)
  if (at) {
    const zone = knownZone(str(series.zone), 'UTC')
    const there = isoToZoned(at, zone)
    return (
      `${there.date}T${there.time}` !== id.slice(0, 16) || num(part.seconds) !== num(series.seconds)
    )
  }
  const day = str(part.day)
  if (day) return day !== id.slice(0, 10) || num(part.days) * 86_400 !== num(series.seconds)
  return true
}

/** Wall times as a list in the reader's language (dates only for an all-day series). */
export function walls(values: unknown, lang: string, dateOnly: boolean): string | null {
  const list = Array.isArray(values) ? values.filter((v): v is string => str(v) !== null) : []
  return list.length ? list.map((v) => wall(v, lang, dateOnly)).join(', ') : null
}
