import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { usePermission } from '@/features/auth/queries'
import { useDemo } from '@/features/backup/demo/queries'

/** On the spaces page of an owner whose installation is still empty (the API's `fresh`):
 *  the way to the first steps, which only the setup wizard leads to by itself. */
export function StartCard() {
  const { t } = useTranslation()
  const owner = usePermission('backup.manage')
  const demo = useDemo(owner)
  if (!owner || !demo.data?.fresh) return null
  return (
    <Link
      to="/welcome"
      className="mb-8 block rounded-lg border bg-accent/50 p-4 hover:bg-accent focus-visible:outline-2"
    >
      <span className="font-medium">{t('setup.welcome.title')}</span>
      <span className="mt-1 block text-sm text-muted-foreground">{t('setup.welcome.start')}</span>
    </Link>
  )
}
