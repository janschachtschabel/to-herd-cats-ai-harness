import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { SaveError } from '@/features/shared/forms'
import { ErrorSmallPrint } from '@/features/shared/states'
import { ApiError } from '@/lib/api'
import { subscriptionError } from './wording'

/** A refused subscription request: a stale version offers to load the current one
 *  (`onReload`); anything else in the subscriptions' words. */
export function SubscriptionError({ error, onReload }: { error: unknown; onReload?: () => void }) {
  const { t } = useTranslation()
  if (!error) return null
  if (error instanceof ApiError && error.isVersionConflict) {
    return <SaveError error={error} onReload={onReload} />
  }
  return (
    <Alert variant="destructive">
      <AlertDescription>
        <p className="font-medium text-destructive">{subscriptionError(t, error)}</p>
        <ErrorSmallPrint error={error} />
      </AlertDescription>
    </Alert>
  )
}
