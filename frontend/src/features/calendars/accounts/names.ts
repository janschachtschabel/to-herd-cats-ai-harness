import type { TFunction } from 'i18next'
import { useTranslation } from 'react-i18next'
import { calendarName } from '../name'
import { useCalendars } from '../queries'
import type { Link } from './queries'

/** A link's name while its calendar is not known here: a CalDAV collection's last
 *  segment, never its whole address (which often holds the login name), else a neutral
 *  word (a Google calendar's id may be an address; R17-10). */
export function remoteName(remoteId: string, t: TFunction): string {
  try {
    const url = new URL(remoteId)
    if (url.protocol === 'https:' || url.protocol === 'http:') {
      const last = url.pathname.split('/').filter(Boolean).pop()
      if (last) return decodeURIComponent(last)
    }
  } catch {
    // not an address
  }
  return t('calendar.accounts.linkUnnamed')
}

/** How a link is named: by its calendar here (worded like the calendar list), else by
 *  `remoteName` while the calendars load or when it is not listed. */
export function useLinkName(): (link: Link) => string {
  const { t } = useTranslation()
  const calendars = useCalendars()
  const names = new Map(calendars.items.map((c) => [c.id, calendarName(t, c, 'personal')]))
  return (link) => names.get(link.calendar_id) ?? remoteName(link.remote_id, t)
}
