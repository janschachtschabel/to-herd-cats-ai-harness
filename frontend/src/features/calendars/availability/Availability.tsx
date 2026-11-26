import { useId, useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import { isZone, viewerZone } from '@/features/automations/zoned'
import { Button } from '@/components/ui/button'
import { ApiError } from '@/lib/api'
import { errorMessage } from '@/lib/errors'
import { useDebouncedValue } from '@/lib/useDebouncedValue'
import { formatDay } from '../display'
import type { EventValues } from '../event/form'
import { FindTime } from './FindTime'
import { PersonRow, type Known, type Person } from './PersonRow'
import { useFreeBusy } from './queries'
import { eventInterval, hourMarks, searchWindow, type Interval } from './timeline'

export type { Person } from './PersonRow'

/** The API asks for at most 50 people at once. */
export const MAX_PEOPLE = 50

/** The attendees' availability on the event's first day in the form's zone (plan M10
 *  decision 4, task 12a): busy bars without titles, the event's own time outlined,
 *  and „Zeit finden“ for slots where everyone is free (`onPick`). People whose
 *  calendar is too dense are said to be not computable; addresses outside the system
 *  are not asked. `editing`: the event itself counts at its stored time. Shown only
 *  with `directory.read` (the caller decides). */
export function Availability({
  people,
  addresses,
  values,
  editing = false,
  onPick,
}: {
  people: Person[]
  addresses: string[]
  values: EventValues
  editing?: boolean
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
  const day = useDebouncedValue(values.startDate, 400)
  const span = useMemo(
    () =>
      /^\d{4}-\d{2}-\d{2}$/.test(day)
        ? searchWindow({ first: day, last: day, zone: shownZone })
        : null,
    [day, shownZone],
  )
  const busy = useFreeBusy(ids, span?.start ?? '', span?.end ?? '', {
    enabled: span !== null,
  })
  const event = eventInterval(values)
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
          editing={editing}
          onPick={onPick}
        />
      </div>
      {span && (
        <p className="text-xs text-muted-foreground">
          {t('calendar.availability.day', { day: formatDay(day, i18n.language), zone: shownZone })}
          {editing && ` ${t('calendar.availability.editing')}`}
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
        span && (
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
                day={span}
                event={event}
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
