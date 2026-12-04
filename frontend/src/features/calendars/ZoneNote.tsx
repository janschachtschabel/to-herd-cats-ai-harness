import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { viewerZone } from '@/features/automations/zoned'

/** Which zone the calendar shows its times in (the person's own, plan M10 decision 9
 *  as changed in task 12a); when this browser's zone differs, it says so and links to
 *  the profile, where she changes hers (R12a-9). */
export function ZoneNote({ zone }: { zone: string }) {
  const { t } = useTranslation()
  const browser = viewerZone()
  return (
    <p className="mt-1 text-sm text-muted-foreground">
      {t('calendar.zone.shown', { zone })}
      {browser !== zone && (
        <>
          {' '}
          {t('calendar.zone.differs', { zone: browser })}{' '}
          <Link to="/profile" className="underline">
            {t('calendar.zone.change')}
          </Link>
        </>
      )}
    </p>
  )
}
