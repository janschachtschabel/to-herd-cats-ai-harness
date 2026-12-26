import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { useStillEmpty } from './queries'

/** On the spaces page of an owner whose installation is still empty: the way to the first
 *  steps, which only the setup wizard leads to by itself. `spaceId`: the shared space. */
export function StartCard({ spaceId }: { spaceId: string | undefined }) {
  const { t } = useTranslation()
  if (!useStillEmpty(spaceId)) return null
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
