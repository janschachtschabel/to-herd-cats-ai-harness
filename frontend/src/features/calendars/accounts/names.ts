import { useTranslation } from 'react-i18next'
import { calendarName } from '../name'
import { useCalendars } from '../queries'
import type { Link } from './queries'

/** How a link is named: by its calendar here (worded like the calendar list), else by
 *  its remote id while the calendars load. */
export function useLinkName(): (link: Link) => string {
  const { t } = useTranslation()
  const calendars = useCalendars()
  const names = new Map(calendars.items.map((c) => [c.id, calendarName(t, c, 'personal')]))
  return (link) => names.get(link.calendar_id) ?? link.remote_id
}
