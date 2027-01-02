import { VIEWS, type CalendarView, type Day } from './dates'

const ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i
const DAY = /^(19\d\d|2[0-3]\d\d)-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/

const INSTANT = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d{1,6})?)?(Z|[+-]\d{2}:\d{2})$/

/** The calendar's address: `space` (one space's
 *  calendars; that page is `/spaces/<id>/calendar`, where the address leads), `view` and
 *  `date` (the day the view shows; today when left out). Opened from elsewhere (the
 *  activity, M10a-C-8): `event` opens that event (`occurrence`: the start of one of
 *  its occurrences, an instant), `subscription` the dialog of that subscription
 *  calendar (its id), `create` the dialog for a new event; the page takes them out of
 *  the address once it opened them. */
export interface CalendarSearch {
  space?: string | undefined
  view?: CalendarView | undefined
  date?: Day | undefined
  event?: string | undefined
  occurrence?: string | undefined
  subscription?: string | undefined
  create?: true | undefined
}

const idOf = (value: unknown) =>
  typeof value === 'string' && ID.test(value) ? value.toLowerCase() : undefined

function isDay(value: unknown): value is Day {
  if (typeof value !== 'string' || !DAY.test(value)) return false
  return new Date(`${value}T00:00:00Z`).toISOString().slice(0, 10) === value
}

/** Every key, undefined when refused (see app/router/search.ts). */
export function calendarSearch(search: Record<string, unknown>): CalendarSearch {
  const view = VIEWS.includes(search.view as CalendarView)
    ? (search.view as CalendarView)
    : undefined
  const event = idOf(search.event)
  const occurrence =
    event &&
    typeof search.occurrence === 'string' &&
    INSTANT.test(search.occurrence) &&
    !Number.isNaN(Date.parse(search.occurrence))
      ? search.occurrence
      : undefined
  return {
    space: idOf(search.space),
    view,
    date: isDay(search.date) ? search.date : undefined,
    event,
    occurrence,
    subscription: idOf(search.subscription),
    create: search.create === true ? true : undefined,
  }
}
