import { useRouter } from '@tanstack/react-router'
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { PageHeader } from '@/features/shared/states'
import { RETURN_KEY } from '../mutations'
import type { Outcome } from './outcome'

/** The page the consent comes back to: what happened in words, and the way back to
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
      <PageHeader title={t('drive.connected.title')} />
      <p role="status" className="mb-4 text-sm">
        {t(`drive.connected.status.${status ?? 'invalid'}`)}
      </p>
      <Button onClick={() => router.history.push(back)}>{t('drive.connected.back')}</Button>
    </div>
  )
}
