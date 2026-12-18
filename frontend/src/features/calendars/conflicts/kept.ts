import type { TFunction } from 'i18next'
import { knownZone } from '@/features/automations/zoned'
import { ruleWords } from '../recurrence/words'
import { moved, num, occurrenceName, type Part, str, walls, whenOf } from './keptTimes'

export { whenOf } from './keptTimes'

/** The kept version as the API stores it (`calendar_sync/canonical.kept`): `event` is
 *  the series or single event, `overrides` its changed occurrences by recurrence id
 *  (a wall time). Times are one of three shapes: a single timed row (`at`, an instant,
 *  and `seconds`), a single all-day row (`day`, `days`) or a series (`start`, a wall
 *  time in `zone`, `seconds`, `all_day`, `rule`, `rdates`, `exdates`). Content: title,
 *  place, text, status, visibility, `busy`, external addresses and her own answer
 *  (`own`, only where she is invited). */
export interface KeptRow {
  label: string
  value: string
  /** A rule shown as stored, beside its words („Eigene Regel“). */
  code?: string
}

/** One changed occurrence: its name (the occurrence it replaced) and what it holds
 *  that the series does not. */
export interface KeptOccurrence {
  label: string
  rows: KeptRow[]
}

export interface KeptView {
  title: string | null
  rows: KeptRow[]
  overrides: KeptOccurrence[]
}

const CONTENT = ['title', 'location', 'description'] as const

function addresses(part: Part): string | null {
  const list = Array.isArray(part.addresses) ? part.addresses.filter(str) : []
  return list.length ? list.join(', ') : null
}

/** The content rows of a part; with `base`, only those that differ from it. */
function contentRows(part: Part, t: TFunction, base?: Part): KeptRow[] {
  const rows: KeptRow[] = []
  const differs = (key: string, value: unknown) =>
    !base || JSON.stringify(value ?? null) !== JSON.stringify(base[key] ?? null)
  const add = (key: string, value: string | null) =>
    value && rows.push({ label: t(`calendar.conflicts.fields.${key}`), value })
  for (const key of CONTENT)
    if ((base || key !== 'title') && differs(key, part[key])) add(key, str(part[key]))
  const words = (group: string, value: string | null) =>
    value && t(`calendar.conflicts.${group}.${value}`, { defaultValue: value })
  if (differs('status', part.status)) add('status', words('status', str(part.status)))
  if (differs('visibility', part.visibility))
    add('visibility', words('visibility', str(part.visibility)))
  if (typeof part.busy === 'boolean' && differs('busy', part.busy))
    add('busy', t(part.busy ? 'calendar.conflicts.busy' : 'calendar.conflicts.free'))
  if (differs('addresses', part.addresses)) add('addresses', addresses(part))
  if (differs('own', part.own)) add('own', words('own', str(part.own)))
  return rows
}

/** The series' times beyond its first occurrence: the rule in words, how many days an
 *  all-day occurrence takes, extra dates and the occurrences left out. */
function seriesRows(event: Part, lang: string, t: TFunction): KeptRow[] {
  const start = str(event.start)
  if (!start) return []
  const allDay = event.all_day === true
  const rows: KeptRow[] = []
  const label = (key: string) => t(`calendar.conflicts.fields.${key}`)
  const rdates = Array.isArray(event.rdates) ? event.rdates.filter(str) : []
  const anchor = {
    day: start.slice(0, 10),
    allDay,
    zone: knownZone(str(event.zone), 'UTC'),
    time: start.slice(11, 16),
  }
  const rule = ruleWords(str(event.rule), rdates, anchor, lang, t)
  if (rule)
    rows.push(
      rule.custom
        ? { label: label('rule'), value: rule.text, code: rule.custom }
        : { label: label('rule'), value: rule.text },
    )
  const days = Math.round(num(event.seconds) / 86_400)
  if (allDay && days > 1)
    rows.push({ label: label('length'), value: t('calendar.conflicts.days', { count: days }) })
  const extra = walls(event.rdates, lang, allDay)
  if (extra) rows.push({ label: label('rdates'), value: extra })
  const left = walls(event.exdates, lang, allDay)
  if (left) rows.push({ label: label('exdates'), value: left })
  return rows
}

/** The kept version as label/value rows (only what it holds) and each changed
 *  occurrence as its own small block of what differs from the series. */
export function keptView(kept: Part, lang: string, zone: string, t: TFunction): KeptView {
  const event = (kept.event ?? {}) as Part
  const when = whenOf(event, lang, zone, t)
  const rows: KeptRow[] = [
    ...(when ? [{ label: t('calendar.conflicts.fields.when'), value: when }] : []),
    ...seriesRows(event, lang, t),
    ...contentRows(event, t),
  ]
  const overrides = Object.entries((kept.overrides ?? {}) as Record<string, Part>)
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([id, part]) => ({
      label: occurrenceName(id, event, part, lang),
      rows: [
        ...(moved(id, event, part)
          ? [{ label: t('calendar.conflicts.fields.when'), value: whenOf(part, lang, zone, t) }]
          : []),
        ...contentRows(part, t, event),
      ],
    }))
  return { title: str(event.title), rows, overrides }
}
