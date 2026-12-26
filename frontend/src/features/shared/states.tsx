import { Inbox, type LucideIcon } from 'lucide-react'
import type { ReactNode, Ref } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { errorDetails, errorMessage } from '@/lib/errors'

export function LoadingState({ rows = 4 }: { rows?: number }) {
  const { t } = useTranslation()
  return (
    <div className="flex flex-col gap-2" role="status" aria-label={t('states.loading')}>
      {Array.from({ length: rows }, (_, i) => (
        <Skeleton key={i} className="h-10 w-full" />
      ))}
    </div>
  )
}

/** Nothing here (yet): why, and what one can do about it (`children`). */
export function EmptyState({
  text,
  icon: Icon = Inbox,
  children,
}: {
  text: string
  icon?: LucideIcon
  children?: ReactNode
}) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-lg border border-dashed p-8 text-center text-sm text-muted-foreground">
      <Icon aria-hidden className="size-6 opacity-60" />
      <p className="max-w-prose">{text}</p>
      {children}
    </div>
  )
}

/** The backend's message and trace id, for whoever reports the problem. */
export function ErrorSmallPrint({ error }: { error: unknown }) {
  const { t } = useTranslation()
  const details = errorDetails(error)
  if (!details) return null
  return (
    <p className="mt-1 font-mono text-xs break-all text-muted-foreground">
      {details.message}
      {details.traceId && <> · {t('states.traceId', { traceId: details.traceId })}</>}
    </p>
  )
}

export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const { t } = useTranslation()
  return (
    <Alert variant="destructive">
      <AlertDescription className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="font-medium text-destructive">{errorMessage(t, error)}</p>
          <ErrorSmallPrint error={error} />
        </div>
        {onRetry && (
          <Button size="sm" variant="outline" onClick={onRetry}>
            {t('actions.retry')}
          </Button>
        )}
      </AlertDescription>
    </Alert>
  )
}

export function PageHeader({
  title,
  description,
  actions,
  children,
  headingRef,
}: {
  title: ReactNode
  description?: ReactNode
  actions?: ReactNode
  children?: ReactNode
  /** A heading the page may focus (`tabIndex=-1`), e.g. when what had the focus is gone. */
  headingRef?: Ref<HTMLHeadingElement>
}) {
  return (
    <header className="mb-6 flex flex-wrap items-start justify-between gap-4">
      <div className="min-w-0 flex-1 basis-64">
        <h1
          ref={headingRef}
          tabIndex={headingRef ? -1 : undefined}
          className="text-xl font-semibold tracking-tight outline-none"
        >
          {title}
        </h1>
        {description && (
          <p className="mt-1 max-w-4xl text-sm text-muted-foreground">{description}</p>
        )}
        {children}
      </div>
      {actions && <div className="flex max-w-full shrink-0 flex-wrap gap-2">{actions}</div>}
    </header>
  )
}

/** A further page that failed, where there is no room for `ErrorState`: one line above
 *  the button that asks for it again. */
export function MoreFailed({ error }: { error: unknown }) {
  const { t } = useTranslation()
  if (!error) return null
  return (
    <p role="alert" className="px-2 py-1 text-xs text-destructive">
      {errorMessage(t, error)}
    </p>
  )
}

/** "Mehr laden" under a paged list; nothing once the last page is in. A further page
 *  that failed (`error`, the list's `moreError`) is said here, the list stays. */
export function LoadMore({
  hasMore,
  loading,
  error,
  onLoad,
}: {
  hasMore: boolean
  loading: boolean
  error: unknown
  onLoad: () => void
}) {
  const { t } = useTranslation()
  if (error && !loading) {
    return (
      <div className="mt-4">
        <ErrorState error={error} onRetry={onLoad} />
      </div>
    )
  }
  if (!hasMore) return null
  return (
    <div className="mt-4 flex justify-center">
      <Button variant="outline" onClick={onLoad} disabled={loading}>
        {loading ? t('states.loadingMore') : t('actions.loadMore')}
      </Button>
    </div>
  )
}
