import { useQueryClient } from '@tanstack/react-query'
import { useRouter, type ErrorComponentProps } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { ErrorSmallPrint } from '@/features/shared/states'
import { errorMessage } from '@/lib/errors'
import { isLostChunk } from './lostChunk'

/**
 * What a failure no page catches shows (review G4-1): a `beforeLoad`, a loader, a lazy
 * page's import or a render that throws. Worded by the app, with a way to try again;
 * a page's code gone after an update offers loading the app anew instead.
 */
export function ErrorPage({ error, reset }: ErrorComponentProps) {
  const { t } = useTranslation()
  const router = useRouter()
  const queryClient = useQueryClient()
  const lost = isLostChunk(error)
  const retry = () => {
    // Failed queries are asked again rather than served from the cache.
    void queryClient.resetQueries({ predicate: (query) => query.state.status === 'error' })
    reset()
    void router.invalidate()
  }
  return (
    <div className="mx-auto flex max-w-lg flex-col gap-3 py-16">
      <Alert variant="destructive">
        <AlertDescription className="flex flex-col gap-3">
          <div>
            <p className="font-medium text-destructive">
              {lost ? t('crash.lostChunk') : t('crash.title')}
            </p>
            <p className="mt-1 text-sm">
              {lost ? t('crash.lostChunkText') : errorMessage(t, error)}
            </p>
            {!lost && <ErrorSmallPrint error={error} />}
          </div>
          <div className="flex flex-wrap gap-2">
            {lost ? (
              <Button size="sm" onClick={() => window.location.reload()}>
                {t('crash.reload')}
              </Button>
            ) : (
              <Button size="sm" variant="outline" onClick={retry}>
                {t('actions.retry')}
              </Button>
            )}
          </div>
        </AlertDescription>
      </Alert>
    </div>
  )
}
