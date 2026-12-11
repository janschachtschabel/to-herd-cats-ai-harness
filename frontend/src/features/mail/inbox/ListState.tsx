import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { ErrorState } from '@/features/shared/states'
import { ApiError } from '@/lib/api'

/** Codes that say the mail server is not to be asked now: it timed out a few times in
 *  a row or the provider asked us to wait (503 with `Retry-After`). */
const RESTING = new Set(['mail.backing_off', 'mail.throttled'])

/** A failed ask of the mail server in words: her own limit (429 `mail.limited`), a
 *  server that is resting, else the error as everywhere; each may be asked again by
 *  hand (nothing asks again on its own). */
export function AskFailed({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  const { t } = useTranslation()
  const code = error instanceof ApiError ? error.code : ''
  const text =
    code === 'mail.limited'
      ? t('mail.list.limited')
      : RESTING.has(code)
        ? t('mail.list.resting')
        : null
  if (!text) return <ErrorState error={error} onRetry={onRetry} />
  return (
    <Alert>
      <AlertDescription className="flex flex-wrap items-start justify-between gap-4 text-foreground">
        <p>{text}</p>
        <Button size="sm" variant="outline" onClick={onRetry}>
          {t('actions.retry')}
        </Button>
      </AlertDescription>
    </Alert>
  )
}
