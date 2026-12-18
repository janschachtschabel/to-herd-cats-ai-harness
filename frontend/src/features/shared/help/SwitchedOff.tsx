import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { hasPermission, useMe } from '@/features/auth/queries'

type Area = 'drive' | 'mail' | 'calendarSync'

/** Where the switch is, and the right that turns it on, per area. */
const SWITCHES: Record<
  Area,
  { to: string; manage: 'drive.manage' | 'mail.manage' | 'calendar.manage' }
> = {
  drive: { to: '/admin/integrations', manage: 'drive.manage' },
  mail: { to: '/admin/integrations', manage: 'mail.manage' },
  calendarSync: { to: '/admin/calendar', manage: 'calendar.manage' },
}

/** Says why connecting is not offered: the area is switched off in this installation
 *  (or the person signs in as a guest, which the frontend cannot tell from her
 *  permissions alone), and who switches it on. With the right to do so, a link there
 *  (review rows R10, R11, P4, CA1). */
export function SwitchedOff({ area }: { area: Area }) {
  const { t } = useTranslation()
  const me = useMe()
  const where = SWITCHES[area]
  return (
    <p className="text-sm text-muted-foreground">
      {t(`help.switchedOff.${area}`)}{' '}
      {hasPermission(me, where.manage) ? (
        <Link to={where.to} className="underline underline-offset-4">
          {t(`help.switchedOff.turnOn.${area}`)}
        </Link>
      ) : (
        t(`help.switchedOff.who.${area}`)
      )}
    </p>
  )
}
