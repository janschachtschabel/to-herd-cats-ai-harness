import { useRouter } from '@tanstack/react-router'
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import type { Outcome } from '@/features/drive/accounts/outcome'
import { PageHeader } from '@/features/shared/states'
import { RETURN_KEY } from '../mutations'

/** The page Gmail's consent comes back to: what happened in words, and the way back to
 *  where she started (kept in this tab before leaving; else her profile). */
export function ConnectedPage({ status }: { status: Outcome | undefined }) {
  const { t } = useTranslation()
  const router = useRouter()
  const [back] = useState(() => {
    try {
      const kept = sessionStorage.getItem(RETURN_KEY)
      return kept?.startsWith('/') && !kept.startsWith('//') ? kept : '/profile'
    } catch {
      return '/profile'
    }
  })
  useEffect(() => {
    try {
      sessionStorage.removeItem(RETURN_KEY)
    } catch {
      // nothing kept
    }
  }, [])
  return (
    <div className="max-w-xl">
      <PageHeader title={t('mail.connected.title')} />
      <p role="status" className="mb-4 text-sm">
        {t(`mail.connected.status.${status ?? 'invalid'}`)}
      </p>
      <Button onClick={() => router.history.push(back)}>{t('mail.connected.back')}</Button>
    </div>
  )
}
