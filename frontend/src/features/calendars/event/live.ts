import type { Occurrence } from '../queries'
import { kindOf, type Opened } from './change'
import type { StoredEvent } from './form'

/** What the window holds of an opened occurrence now: found by its event and
 *  recurrence id (one made an override since, by its series and recurrence id);
 *  `gone` once the window answered without it, null while it cannot tell (loading,
 *  or an agenda whose loaded pages end before it). */
export type InWindow = Occurrence | 'gone' | null

export function inWindow(
  opened: Occurrence,
  items: readonly Occurrence[],
  { answered, complete }: { answered: boolean; complete: boolean },
): InWindow {
  const found = items.find(
    (o) =>
      o.recurrence_id === opened.recurrence_id &&
      (o.event_id === opened.event_id ||
        (opened.recurrence_id !== null && o.series_id === opened.event_id)),
  )
  if (found) return found
  if (!answered) return null
  const reached = complete || items.some((o) => Date.parse(o.start) >= Date.parse(opened.start))
  return reached ? 'gone' : null
}

/** The opened occurrence as it is now (review M10a-C-1): a single event's or an
 *  override's times from its stored row, a series occurrence's from the window by its
 *  recurrence id; `gone` when the window answered without it. While nothing fresher
 *  is known, the occurrence as it was opened. */
export function currentOf(
  opened: Occurrence,
  stored: StoredEvent | undefined,
  found: InWindow,
): Occurrence | 'gone' {
  if (stored && kindOf(stored) !== 'series')
    return {
      ...opened,
      start: stored.starts_at,
      end: stored.ends_at,
      all_day: stored.all_day,
      status: stored.status,
    }
  if (found === 'gone') return 'gone'
  return found ?? opened
}

/** Whether an occurrence's times differ from the ones a form was opened with. */
export function timesMoved(was: Occurrence, now: Occurrence): boolean {
  return (
    Date.parse(was.start) !== Date.parse(now.start) ||
    Date.parse(was.end) !== Date.parse(now.end) ||
    was.all_day !== now.all_day
  )
}

/** The row an opened series occurrence lives in now, when the window shows it as an
 *  override made since (review RC-M10a-6): the dialog then shows that row. */
export function movedTo(opened: Occurrence, found: InWindow): string | null {
  return found && found !== 'gone' && found.event_id !== opened.event_id ? found.event_id : null
}

/** Whether the event (or an override's series) changed since the form was opened, or
 *  the occurrence became an override (another row). */
export function changedSince(was: Opened, now: Opened): boolean {
  if (was.event.id !== now.event.id || was.event.version !== now.event.version) return true
  return Boolean(was.series && now.series && was.series.version !== now.series.version)
}
