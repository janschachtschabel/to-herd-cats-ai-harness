import { CheckCheck } from 'lucide-react'
import { useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { useSpaces } from '@/features/spaces/queries'
import {
  EmptyState,
  ErrorState,
  LoadingState,
  LoadMore,
  PageHeader,
} from '@/features/shared/states'
import { errorMessage } from '@/lib/errors'
import { ActivityItem } from './ActivityItem'
import { useActivity, useReadAllActivity } from './queries'

/** "Activity" (spec 6.2): what concerns me, newest first. Each entry leads into its
 *  conversation (and counts as read); "done" puts it away. */
export function ActivityPage() {
  const { t } = useTranslation()
  const [includeDone, setIncludeDone] = useState(false)
  const activity = useActivity(includeDone)
  const readAll = useReadAllActivity()
  const spaces = useSpaces()
  const spaceNames = useMemo(
    () => new Map(spaces.items.map((space) => [space.id, space.name])),
    [spaces.items],
  )
  return (
    <div>
      <PageHeader
        title={t('activity.title')}
        description={t('activity.description')}
        actions={
          <Button variant="outline" onClick={() => readAll.mutate()} disabled={readAll.isPending}>
            <CheckCheck aria-hidden />
            {t('activity.readAll')}
          </Button>
        }
      />
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b">
        <div role="tablist" aria-label={t('activity.tabs')} className="flex">
          <span
            role="tab"
            aria-selected
            className="border-b-2 border-primary px-3 py-2 text-sm font-medium"
          >
            {t('activity.forMe')}
          </span>
        </div>
        <label className="flex items-center gap-2 pb-2 text-sm text-muted-foreground">
          <input
            type="checkbox"
            className="accent-primary"
            checked={includeDone}
            onChange={(event) => setIncludeDone(event.target.checked)}
          />
          {t('activity.showDone')}
        </label>
      </div>
      {readAll.error ? <p role="alert">{errorMessage(t, readAll.error)}</p> : null}
      {activity.isPending ? (
        <LoadingState />
      ) : activity.isError ? (
        <ErrorState error={activity.error} onRetry={() => void activity.refetch()} />
      ) : activity.items.length === 0 ? (
        <EmptyState text={t('activity.empty')} />
      ) : (
        <ul className="flex flex-col gap-2">
          {activity.items.map((entry) => (
            <ActivityItem key={entry.id} entry={entry} spaceNames={spaceNames} />
          ))}
        </ul>
      )}
      <LoadMore
        hasMore={activity.hasMore}
        loading={activity.loadingMore}
        error={activity.moreError}
        onLoad={activity.loadMore}
      />
    </div>
  )
}
