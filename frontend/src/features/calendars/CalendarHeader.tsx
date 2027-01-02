import { Link } from '@tanstack/react-router'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { PageHeader } from '@/features/shared/states'
import type { CalendarSearch } from './search'
import { ZoneNote } from './ZoneNote'

/** The calendar's own page has a page's heading; within a space the space's stands above
 *  its tabs, so here it is a section's, with the way to all of one's calendars. */
export function CalendarHeader({
  search,
  zone,
  actions,
}: {
  search: CalendarSearch
  zone: string
  actions: ReactNode
}) {
  const { t } = useTranslation()
  if (!search.space)
    return (
      <PageHeader title={t('calendar.title')} actions={actions}>
        <ZoneNote zone={zone} />
      </PageHeader>
    )
  return (
    <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
      <div className="min-w-0">
        <h2 className="text-base font-semibold">{t('calendar.title')}</h2>
        <ZoneNote zone={zone} />
        <Link
          to="/calendar"
          search={{ view: search.view, date: search.date }}
          className="text-sm underline"
        >
          {t('calendar.showAll')}
        </Link>
      </div>
      <div className="flex max-w-full shrink-0 flex-wrap gap-2">{actions}</div>
    </div>
  )
}
