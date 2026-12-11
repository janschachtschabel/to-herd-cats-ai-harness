import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { codeText } from '@/lib/errors'
import type { Draft } from '../queries'

/** Where a draft stands, in words: failed names why (it stays changeable); unknown says
 *  the mail may have gone and is never sent again on its own. */
export function SendState({ draft }: { draft: Draft }) {
  const { t } = useTranslation()
  const why = (draft.last_code && codeText(t, draft.last_code)) || t('mail.state.noWhy')
  if (draft.state === 'failed') {
    return (
      <Alert variant="destructive">
        <AlertDescription className="text-destructive">
          {t('mail.state.failedWhy', { why })}
        </AlertDescription>
      </Alert>
    )
  }
  if (draft.state === 'unknown') {
    return (
      <Alert variant="destructive">
        <AlertDescription className="text-destructive">
          {t('mail.state.unknownWhy', { why })}
        </AlertDescription>
      </Alert>
    )
  }
  if (draft.state === 'sending') {
    return (
      <p role="status" className="text-sm">
        {t('mail.state.sending')}
      </p>
    )
  }
  if (draft.state === 'sent') {
    return (
      <p role="status" className="text-sm">
        {draft.last_code === 'mail.sent_copy_failed'
          ? t('mail.state.copyFailed')
          : t('mail.state.sent')}
      </p>
    )
  }
  return null
}
