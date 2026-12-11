import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { SaveError } from '@/features/shared/forms'
import { ErrorSmallPrint } from '@/features/shared/states'
import { ApiError } from '@/lib/api'
import { errorMessage } from '@/lib/errors'

/** A refusal from asking the mail servers: names which server (`details.part`, `imap`
 *  or `smtp`) when the answer says so; else as every save error. */
export function MailError({ error, onReload }: { error: unknown; onReload?: () => void }) {
  const { t } = useTranslation()
  const part = error instanceof ApiError ? error.details?.part : undefined
  if (part !== 'imap' && part !== 'smtp') return <SaveError error={error} onReload={onReload} />
  return (
    <Alert variant="destructive">
      <AlertDescription>
        <p className="font-medium text-destructive">
          {t(`mail.imap.part.${part}`, { text: errorMessage(t, error) })}
        </p>
        <ErrorSmallPrint error={error} />
      </AlertDescription>
    </Alert>
  )
}
