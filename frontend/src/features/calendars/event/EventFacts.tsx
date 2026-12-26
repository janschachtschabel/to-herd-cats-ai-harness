import { useTranslation } from 'react-i18next'
import { eventIcsUrl } from '../attendees/queries'
import { calendarLabel, type CalendarInfo } from '../display'
import type { Occurrence } from '../queries'
import type { StoredEvent } from './form'

/** What an opened event says of itself (`EventView`): its place, calendar, outside
 *  organiser (full sight only) and AI mark, its `.ics` link and its text. */
export function EventFacts({
  stored,
  occurrence,
  calendar,
  full,
}: {
  stored: StoredEvent | undefined
  occurrence: Occurrence
  calendar: CalendarInfo | undefined
  full: boolean
}) {
  const { t } = useTranslation()
  return (
    <>
      <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
        {(stored?.location ?? occurrence.location) && (
          <>
            <dt className="text-muted-foreground">{t('calendar.event.location')}</dt>
            <dd>{stored?.location ?? occurrence.location}</dd>
          </>
        )}
        <dt className="text-muted-foreground">{t('calendar.event.calendar')}</dt>
        <dd>{calendarLabel(t, calendar)}</dd>
        {full && stored?.organizer_email && (
          <>
            <dt className="text-muted-foreground">{t('calendar.event.organiserAddress')}</dt>
            <dd>{stored.organizer_email}</dd>
          </>
        )}
        {stored?.by_agent && (
          <>
            <dt className="text-muted-foreground">{t('calendar.event.aiMark')}</dt>
            <dd>{t('calendar.event.byAgent')}</dd>
          </>
        )}
      </dl>
      {stored?.description && (
        <div className="text-sm">
          <h3 className="sr-only">{t('calendar.view.description')}</h3>
          <p className="whitespace-pre-wrap">{stored.description}</p>
        </div>
      )}
      {stored && (
        <a
          href={eventIcsUrl(stored.id)}
          download
          className="self-start text-xs text-muted-foreground underline"
        >
          {t('calendar.transfer.exportEvent')}
        </a>
      )}
    </>
  )
}
