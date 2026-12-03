import { useTranslation } from 'react-i18next'
import {
  EmptyState,
  ErrorState,
  LoadingState,
  LoadMore,
  PageHeader,
} from '@/features/shared/states'
import { ConflictCard } from './ConflictCard'
import { useConflicts } from './queries'

/** „Konflikte beim Abgleich“ (`/calendar/conflicts`): where both sides changed an event,
 *  the provider's version won and mine stays here 30 days to read, never to restore. */
export function ConflictsPage() {
  const { t } = useTranslation()
  const conflicts = useConflicts()
  return (
    <div className="flex max-w-3xl flex-col gap-4">
      <PageHeader
        title={t('calendar.conflicts.title')}
        description={t('calendar.conflicts.description')}
      />
      {conflicts.isPending ? (
        <LoadingState rows={2} />
      ) : conflicts.isError ? (
        <ErrorState error={conflicts.error} onRetry={conflicts.refetch} />
      ) : conflicts.items.length === 0 ? (
        <EmptyState text={t('calendar.conflicts.empty')} />
      ) : (
        <>
          {conflicts.items.map((conflict) => (
            <ConflictCard key={conflict.id} conflict={conflict} />
          ))}
          <LoadMore
            hasMore={conflicts.hasMore}
            loading={conflicts.loadingMore}
            onLoad={conflicts.loadMore}
          />
        </>
      )}
    </div>
  )
}
