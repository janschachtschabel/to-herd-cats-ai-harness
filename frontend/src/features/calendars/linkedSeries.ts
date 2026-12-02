import type { StoredEvent } from './event/form'
import type { Occurrence } from './queries'

/** One page of the window `[from, to)` asked for one series (`useSeriesOccurrence`). */
export type SeriesPage = (
  from: string,
  to: string,
  cursor: string | undefined,
) => Promise<{ items: Occurrence[]; next_cursor?: string | null }>

const DAY = 86_400_000
/** How far the search looks, in widening steps from now (and back from the end). */
const SPANS = [31, 366, 731]
/** Pages read per step at most (100 occurrences each). */
const PAGES = 10

const iso = (time: number) => new Date(time).toISOString()

/** The occurrence a link to a series without one opens (review RC-M10a-7): its next
 *  live occurrence from `now` (an override of it counts; one under way too), else its
 *  last one before; null when the steps find none. Never the series' first occurrence
 *  as stored: that one may be deleted or moved. */
export async function seriesOccurrence(
  series: StoredEvent,
  now: number,
  pageOf: SeriesPage,
): Promise<Occurrence | null> {
  const ours = (o: Occurrence) => o.event_id === series.id || o.series_id === series.id
  const first = Date.parse(series.starts_at)
  const until = series.recurs_until ? Date.parse(series.recurs_until) : Infinity
  const from = Math.max(now, first)
  let start = from
  for (const span of SPANS) {
    if (start >= until) break
    const end = Math.min(from + span * DAY, until)
    const hit = await scan(pageOf, start, end, ours, 'first')
    if (hit) return hit
    start = end
  }
  const last = Math.min(now, until)
  let end = last
  for (const span of SPANS) {
    if (end <= first) break
    const begin = Math.max(first, last - span * DAY)
    const hit = await scan(pageOf, begin, end, ours, 'last')
    if (hit) return hit
    end = begin
  }
  return null
}

/** The first or last occurrence in `[from, to)` that `ours` takes, reading at most
 *  `PAGES` pages. */
async function scan(
  pageOf: SeriesPage,
  from: number,
  to: number,
  ours: (o: Occurrence) => boolean,
  which: 'first' | 'last',
): Promise<Occurrence | null> {
  let cursor: string | undefined
  let found: Occurrence | null = null
  for (let read = 0; read < PAGES; read++) {
    const page = await pageOf(iso(from), iso(to), cursor)
    for (const item of page.items) {
      if (!ours(item)) continue
      if (which === 'first') return item
      found = item
    }
    if (!page.next_cursor) return found
    cursor = page.next_cursor
  }
  // More pages than read: no first among them, and the last is not known.
  return null
}
