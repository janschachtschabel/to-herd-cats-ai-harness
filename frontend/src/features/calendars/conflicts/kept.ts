import type { TFunction } from 'i18next'
import { formatDateTime, formatDay } from '@/lib/format'

/** The kept version as the API stores it (`calendar_sync/canonical.kept`): `event` is
 *  the series or single event, `overrides` its changed occurrences by recurrence id
 *  (a wall time). Times are one of three shapes: a single timed row (`at`, an instant,
 *  and `seconds`), a single all-day row (`day`, `days`) or a series (`start`, a wall
 *  time in `zone`, `seconds`, `all_day`, `rule`, `rdates`, `exdates`). */
type Part = Record<string, unknown>

export interface KeptRow {
  label: string
  value: string
}

export interface KeptView {
  title: string | null
  rows: KeptRow[]
  overrides: KeptRow[]
}

const str = (value: unknown): string | null =>
  typeof value === 'string' && value !== '' ? value : null
const num = (value: unknown): number => (typeof value === 'number' ? value : 0)

/** A wall time (no zone) as written, in the reader's language. */
function wall(value: string, lang: string, dateOnly: boolean): string {
  if (dateOnly) return formatDay(value.slice(0, 10), lang)
  return formatDateTime(`${value.slice(0, 19)}Z`, lang, 'UTC')
}

/** When a part takes place, in the reader's `zone` for an instant. */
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
  const allDay = part.all_day === true
  const first = wall(start, lang, allDay)
  const zoneName = str(part.zone)
  return zoneName && !allDay
    ? t('calendar.conflicts.seriesFromZoned', { when: first, zone: zoneName })
    : t('calendar.conflicts.seriesFrom', { when: first })
}

function said(part: Part, t: TFunction): string[] {
  const out: string[] = []
  const status = str(part.status)
  if (status) out.push(t(`calendar.conflicts.status.${status}`, { defaultValue: status }))
  if (part.visibility === 'private') out.push(t('calendar.conflicts.private'))
  return out
}

/** The kept version as label/value rows (only what it holds) and its changed
 *  occurrences, each one line. */
export function keptView(kept: Part, lang: string, zone: string, t: TFunction): KeptView {
  const event = (kept.event ?? {}) as Part
  const rows: KeptRow[] = []
  const add = (key: string, value: string | null) =>
    value && rows.push({ label: t(`calendar.conflicts.fields.${key}`), value })
  add('when', whenOf(event, lang, zone, t))
  add('rule', str(event.rule))
  add('location', str(event.location))
  add('description', str(event.description))
  const status = str(event.status)
  add('status', status && t(`calendar.conflicts.status.${status}`, { defaultValue: status }))
  const visibility = str(event.visibility)
  add(
    'visibility',
    visibility && t(`calendar.conflicts.visibility.${visibility}`, { defaultValue: visibility }),
  )
  if (typeof event.busy === 'boolean')
    add('busy', t(event.busy ? 'calendar.conflicts.busy' : 'calendar.conflicts.free'))
  const addresses = Array.isArray(event.addresses) ? event.addresses.filter(str) : []
  add('addresses', addresses.length ? addresses.join(', ') : null)
  const overrides = Object.entries((kept.overrides ?? {}) as Record<string, Part>)
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([recurrenceId, part]) => ({
      label: wall(recurrenceId, lang, recurrenceId.length <= 10),
      value: [whenOf(part, lang, zone, t), ...said(part, t)].filter(Boolean).join(' · '),
    }))
  return { title: str(event.title), rows, overrides }
}
