import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { AppShell } from '@/app/shell/AppShell'
import { Button } from '@/components/ui/button'
import { useMe } from '@/features/auth/queries'

export function NotFoundPage() {
  const { t } = useTranslation()
  return (
    <div className="mx-auto flex max-w-md flex-col items-center gap-3 py-24 text-center">
      <h1 className="text-xl font-semibold">{t('notFound.title')}</h1>
      <p className="text-sm text-muted-foreground">{t('notFound.text')}</p>
      <Button asChild variant="outline">
        <Link to="/spaces">{t('notFound.back')}</Link>
      </Button>
    </div>
  )
}

/** An address no page has: inside the shell for who is signed in, so the way back is
 *  the sidebar as ever; alone for anybody else. */
export function UnknownAddress() {
  if (!useMe()) return <NotFoundPage />
  return (
    <AppShell>
      <NotFoundPage />
    </AppShell>
  )
}
