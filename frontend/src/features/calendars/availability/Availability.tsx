import { useId, useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import { isZone, isoToZoned, viewerZone } from '@/features/automations/zoned'
import { Button } from '@/components/ui/button'
import { ApiError } from '@/lib/api'
import { errorMessage } from '@/lib/errors'
import { useDebouncedValue } from '@/lib/useDebouncedValue'
import { formatDay } from '../display'
import type { EventValues } from '../event/form'
import { FindTime } from './FindTime'
import { PersonRow, type Known, type Person } from './PersonRow'
import { useFreeBusy, type LeftOut } from './queries'
import { eventInterval, hourMarks, MAX_SPAN_MS, searchWindow, type Interval } from './timeline'

export type { Person } from './PersonRow'

/** The API asks for at most 50 people at once. */
export const MAX_PEOPLE = 50

const DAY = /^\d{4}-\d{2}-\d{2}$/

/** The attendees' availability for the event in the form's zone (plan M10 decision 4,
 *  task 12a): busy bars without titles on the event's first day, the event's own time
 *  outlined, a sentence per person on the chosen time, and „Zeit finden“ for slots
 *  where everyone is free (`onPick`). Busy times are asked for every day the event
 *  touches, so „frei“ is said of the whole chosen time, and only once the question
 *  holds the form's times (R12a-1). People whose calendar is too dense are said to be
 *  not computable; addresses outside the system are not asked. `exceptEvent`: the
 *  event being changed, which the server leaves out (it would make everyone busy at
 *  its own time). Shown only with `directory.read` (the caller decides). */
export function Availability({
  people,
  addresses,
  values,
  exceptEvent,
  onPick,
}: {
  people: Person[]
  addresses: string[]
  values: EventValues
  exceptEvent?: LeftOut | undefined
  onPick: (slot: Interval) => void
}) {
  const { t, i18n } = useTranslation()
  const headingId = useId()
  const zone = values.zone
  // Times are shown in the event's zone; one this browser does not know (the server
  // may) in the browser's own, so that nothing fails to draw.
  const shownZone = isZone(zone) ? zone : viewerZone()
  const asked = useMemo(() => people.slice(0, MAX_PEOPLE), [people])
  const ids = useMemo(() => asked.map((p) => p.id), [asked])
  const event = eventInterval(shownZone === zone ? values : { ...values, zone: shownZone })
  // The days asked: from the start's day to the day the event ends on (debounced, as
  // each question is counted).
  const lastDay = event
    ? isoToZoned(new Date(Date.parse(event.end) - 1).toISOString(), shownZone).date
    : values.startDate
  const wanted = `${values.startDate}/${lastDay > values.startDate ? lastDay : values.startDate}`
  const days = useDebouncedValue(wanted, 400)
  const [day = '', last = ''] = days.split('/')
  const span = useMemo(() => {
    if (!DAY.test(day) || !DAY.test(last)) return null
    const window = searchWindow({ first: day, last, zone: shownZone })
    return Date.parse(window.end) - Date.parse(window.start) > MAX_SPAN_MS ? null : window
  }, [day, last, shownZone])
  const shownDay = useMemo(
    () => (span ? searchWindow({ first: day, last: day, zone: shownZone }) : null),
    [span, day, shownZone],
  )
  const busy = useFreeBusy(ids, span?.start ?? '', span?.end ?? '', {
    enabled: span !== null,
    exceptEvent,
  })
  // Free or busy is said only of a question that holds the event as the form has it.
  const judged =
    span !== null &&
    event !== null &&
    days === wanted &&
    Date.parse(span.start) <= Date.parse(event.start) &&
    Date.parse(event.end) <= Date.parse(span.end)
  const limited = busy.error instanceof ApiError && busy.error.status === 429

  const knownOf = (id: string): Known => {
    const answer = busy.data
    if (!answer) return { state: 'busy', spans: [] }
    if (answer.not_computable.includes(id)) return { state: 'not_computable' }
    const entry = answer.people.find((p) => p.person_id === id)
    return entry ? { state: 'busy', spans: entry.busy } : { state: 'unknown' }
  }

  return (
    <section aria-labelledby={headingId} className="flex flex-col gap-2">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 id={headingId} className="text-sm font-medium">
          {t('calendar.availability.title')}
        </h3>
        <FindTime
          people={asked}
          values={values}
          shownZone={shownZone}
          exceptEvent={exceptEvent}
          onPick={onPick}
        />
      </div>
      {span && (
        <p className="text-xs text-muted-foreground">
          {t('calendar.availability.day', { day: formatDay(day, i18n.language), zone: shownZone })}
        </p>
      )}
      {people.length > MAX_PEOPLE && (
        <p className="text-xs text-muted-foreground">
          {t('calendar.availability.first', { count: MAX_PEOPLE })}
        </p>
      )}
      {busy.isError ? (
        <div role="alert" className="flex flex-col items-start gap-1 text-sm">
          <p className={limited ? 'text-foreground' : 'text-destructive'}>
            {errorMessage(t, busy.error)}
          </p>
          <Button type="button" size="sm" variant="outline" onClick={() => void busy.refetch()}>
            {t('actions.retry')}
          </Button>
        </div>
      ) : busy.isPending && ids.length > 0 && span ? (
        <p className="text-sm text-muted-foreground">{t('calendar.availability.loading')}</p>
      ) : (
        shownDay && (
          <div className="flex flex-col gap-1.5">
            <div
              aria-hidden
              className="grid grid-cols-[minmax(0,9rem)_1fr] gap-x-3 text-xs text-muted-foreground"
            >
              <span />
              <span className="relative h-4">
                {hourMarks(day, shownZone).map(({ hour, left }) => (
                  <span
                    key={hour}
                    className="absolute -translate-x-1/2 tabular-nums first:translate-x-0 last:-translate-x-full"
                    style={{ left: `${left}%` }}
                  >
                    {String(hour).padStart(2, '0')}
                  </span>
                ))}
              </span>
            </div>
            {asked.map((person) => (
              <PersonRow
                key={person.id}
                person={person}
                known={knownOf(person.id)}
                day={shownDay}
                event={event}
                judged={judged}
                zone={shownZone}
              />
            ))}
          </div>
        )
      )}
      {addresses.length > 0 && (
        <p className="text-xs text-muted-foreground">
          {t('calendar.availability.addresses', { addresses: addresses.join(', ') })}
        </p>
      )}
    </section>
  )
}
