import type { Schemas } from '@/lib/api'
import { addDays, type Day } from '../dates'

export type Overlay = Schemas['OverlayOut']
export type OverlayKind = Schemas['OverlayKind']

/** The kinds in the order a day shows them: a sprint runs over the day, a due ticket lies
 *  on it, an automation's term has its time. */
export const OVERLAY_KINDS: readonly OverlayKind[] = ['sprints', 'tickets', 'automations']

const rank = (overlay: Overlay) => OVERLAY_KINDS.indexOf(overlay.kind)

/** Whether `day` names a sprint that runs over it: where it begins in the range, and
 *  again where each further week of the range begins (a month's rows). A sprint of two
 *  weeks on each of its days would cover everything else. */
const begins = (day: Day, first: Day, range: Day) => {
  if (day === first) return true
  const days = (Date.parse(day) - Date.parse(range)) / 86_400_000
  return days % 7 === 0
}

/** The overlays of each day of `range` that names them (the API's days: a sprint's
 *  first day and each week it goes on, an automation's term on its day in the viewer's
 *  zone), in the order the views show them. */
export function overlaysByDay(
  overlays: readonly Overlay[],
  range: { first: Day; last: Day },
): Map<Day, Overlay[]> {
  const days = new Map<Day, Overlay[]>()
  const sorted = [...overlays].sort(
    (a, b) =>
      rank(a) - rank(b) || (a.at ?? '').localeCompare(b.at ?? '') || a.title.localeCompare(b.title),
  )
  for (const overlay of sorted) {
    const first = overlay.starts_on > range.first ? overlay.starts_on : range.first
    const last = overlay.ends_on < range.last ? overlay.ends_on : range.last
    for (let day = first; day <= last; day = addDays(day, 1)) {
      if (overlay.kind === 'sprints' && !begins(day, first, range.first)) continue
      const list = days.get(day)
      if (list) list.push(overlay)
      else days.set(day, [overlay])
    }
  }
  return new Map([...days.entries()].sort(([a], [b]) => a.localeCompare(b)))
}

/** The agenda's form of `overlaysByDay`: each overlay only on the first day it lies on
 *  (a sprint once, with its days in its line, not once a week); a day left
 *  with none goes. */
export function firstDayOnly(days: ReadonlyMap<Day, Overlay[]>): Map<Day, Overlay[]> {
  const seen = new Set<string>()
  const kept = new Map<Day, Overlay[]>()
  for (const [day, list] of days) {
    const fresh = list.filter((overlay) => {
      const key = `${overlay.kind}/${overlay.id}`
      if (seen.has(key)) return false
      seen.add(key)
      return true
    })
    if (fresh.length > 0) kept.set(day, fresh)
  }
  return kept
}
