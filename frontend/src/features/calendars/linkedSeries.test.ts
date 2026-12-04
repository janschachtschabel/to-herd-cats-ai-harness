import { describe, expect, test } from 'vitest'
import { makeEvent, makeOccurrence } from '@/test/calendars'
import { seriesOccurrence, type SeriesPage } from './linkedSeries'

// Review RC-M10a-7: a link to a series without an occurrence opens its next live
// occurrence from now, else its last; never the stored first one.
const NOW = Date.parse('2026-12-02T12:00:00Z')
const series = makeEvent({
  id: 'weekly',
  rrule: 'FREQ=WEEKLY',
  starts_at: '2026-11-05T09:00:00Z',
  ends_at: '2026-11-05T10:00:00Z',
})
const at = (start: string, extra = {}) =>
  makeOccurrence({ event_id: 'weekly', start, end: start, recurring: true, ...extra })

/** Pages of the occurrences that overlap each asked window, `size` per page. */
function pages(all: ReturnType<typeof at>[], size = 100) {
  const asked: string[] = []
  const pageOf: SeriesPage = async (from, to, cursor) => {
    asked.push(`${from}/${to}`)
    const inside = all.filter((o) => o.start >= from && o.start < to)
    const skip = Number(cursor ?? 0)
    const next = skip + size < inside.length ? String(skip + size) : null
    return { items: inside.slice(skip, skip + size), next_cursor: next }
  }
  return { pageOf, asked }
}

describe('seriesOccurrence', () => {
  test('the next occurrence from now, an override of the series included', async () => {
    const other = makeOccurrence({ event_id: 'other', start: '2026-12-03T08:00:00.000Z' })
    const moved = at('2026-12-04T15:00:00.000Z', { event_id: 'moved', series_id: 'weekly' })
    const { pageOf } = pages([other, moved, at('2026-12-10T09:00:00.000Z')])
    expect(await seriesOccurrence(series, NOW, pageOf)).toBe(moved)
  })

  test('looks further out in steps when the next weeks hold none', async () => {
    const later = at('2027-06-03T09:00:00.000Z')
    const { pageOf, asked } = pages([later])
    expect(await seriesOccurrence(series, NOW, pageOf)).toBe(later)
    expect(asked).toHaveLength(2)
  })

  test('an ended series opens its last occurrence', async () => {
    const ended = { ...series, recurs_until: '2026-11-26T10:00:00Z' }
    const last = at('2026-11-26T09:00:00.000Z')
    const { pageOf, asked } = pages([at('2026-11-19T09:00:00.000Z'), last])
    expect(await seriesOccurrence(ended, NOW, pageOf)).toBe(last)
    // Nothing is asked after its end.
    expect(asked.every((window) => window.split('/')[1]! <= '2026-11-26T10:00:00.000Z')).toBe(true)
  })

  test('the last is taken over every page of its step', async () => {
    const ended = { ...series, recurs_until: '2026-11-27T00:00:00Z' }
    const days = Array.from({ length: 5 }, (_, i) => at(`2026-11-2${i + 2}T09:00:00.000Z`))
    const { pageOf } = pages(days, 2)
    expect(await seriesOccurrence(ended, NOW, pageOf)).toBe(days[4])
  })

  test('none found: null', async () => {
    const { pageOf } = pages([])
    expect(await seriesOccurrence(series, NOW, pageOf)).toBeNull()
  })
})
