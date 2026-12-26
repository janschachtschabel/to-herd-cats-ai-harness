import { BellRing, CheckCheck } from 'lucide-react'
import { useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { dayKey } from '@/features/messaging/conversation/timeline'
import { useDayLabel } from '@/features/shared/dayLabel'
import { useSpaces } from '@/features/spaces/queries'
import {
  EmptyState,
  ErrorState,
  LoadingState,
  LoadMore,
  PageHeader,
} from '@/features/shared/states'
import type { ActivityEntry } from '@/lib/api'
import { errorMessage } from '@/lib/errors'
import { ActivityItem } from './ActivityItem'
import { useActivity, useReadAllActivity } from './queries'
import { useSpaceName } from '@/features/spaces/useSpaceName'

interface Day {
  key: string
  at: string
  entries: ActivityEntry[]
}

/** The entries by the reader's day, in the order they came (newest first). */
function byDay(entries: readonly ActivityEntry[]): Day[] {
  const days: Day[] = []
  for (const entry of entries) {
    const key = dayKey(entry.created_at)
    const last = days.at(-1)
    if (last?.key === key) last.entries.push(entry)
    else days.push({ key, at: entry.created_at, entries: [entry] })
  }
  return days
}

/** "Activity" (spec 6.2): what concerns me, newest first. Each entry leads into its
 *  conversation (and counts as read); "done" puts it away. */
export function ActivityPage() {
  const { t } = useTranslation()
  const nameOf = useSpaceName()
  const [includeDone, setIncludeDone] = useState(false)
  const activity = useActivity(includeDone)
  const readAll = useReadAllActivity()
  const dayLabel = useDayLabel()
  const spaces = useSpaces()
  const spaceNames = useMemo(
    () => new Map(spaces.items.map((space) => [space.id, nameOf(space)])),
    [spaces.items, nameOf],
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
      <label className="mb-4 flex w-fit items-center gap-2 text-sm text-muted-foreground">
        <input
          type="checkbox"
          className="accent-primary"
          checked={includeDone}
          onChange={(event) => setIncludeDone(event.target.checked)}
        />
        {t('activity.showDone')}
      </label>
      {readAll.error ? <p role="alert">{errorMessage(t, readAll.error)}</p> : null}
      {activity.isPending ? (
        <LoadingState />
      ) : activity.isError ? (
        <ErrorState error={activity.error} onRetry={() => void activity.refetch()} />
      ) : activity.items.length === 0 ? (
        <EmptyState icon={BellRing} text={t('activity.empty')} />
      ) : (
        <div className="flex flex-col gap-5">
          {byDay(activity.items).map((day) => (
            <section key={day.key} aria-label={dayLabel(day.at)}>
              <h2 className="mb-1.5 text-sm font-medium text-muted-foreground">
                {dayLabel(day.at)}
              </h2>
              <ul className="divide-y overflow-hidden rounded-lg border">
                {day.entries.map((entry) => (
                  <ActivityItem key={entry.id} entry={entry} spaceNames={spaceNames} />
                ))}
              </ul>
            </section>
          ))}
        </div>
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
