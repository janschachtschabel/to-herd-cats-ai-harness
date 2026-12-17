import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { adminLinks, type AdminLink } from '@/app/shell/nav'
import { hasPermission, useMe } from '@/features/auth/queries'
import { PageHeader } from '@/features/shared/states'

const CARD = 'block h-full rounded-lg border p-4 hover:bg-muted/50 focus-visible:outline-2'

/** The one sentence of each administration page, keyed by its path's last part. */
function cardKey(link: AdminLink): string {
  return `adminHome.cards.${link.to.replace('/admin/', '')}`
}

/** `/admin` (plan Schlusspaket Task 8): one card per page one may open (from
 *  `/auth/me`), each with a sentence on what it is for. */
export function AdminHome() {
  const { t } = useTranslation()
  const me = useMe()
  const links = adminLinks(me)
  return (
    <div>
      <PageHeader title={t('adminHome.title')} description={t('adminHome.description')} />
      <ul className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {hasPermission(me, 'backup.manage') && (
          // The first owner's next steps (plan Einrichtungsassistent, Task 4), kept here.
          <li>
            <Link to="/welcome" className={CARD}>
              <span className="font-medium">{t('setup.welcome.title')}</span>
              <span className="mt-1 block text-sm text-muted-foreground">
                {t('setup.welcome.adminCard')}
              </span>
            </Link>
          </li>
        )}
        {links.map((link) => (
          <li key={link.to}>
            <Link to={link.to} className={CARD}>
              <span className="font-medium">{t(link.labelKey)}</span>
              <span className="mt-1 block text-sm text-muted-foreground">{t(cardKey(link))}</span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  )
}
