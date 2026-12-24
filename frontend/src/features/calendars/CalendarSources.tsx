import { ErrorState, LoadingState } from '@/features/shared/states'
import { CalendarList } from './CalendarList'
import type { useCalendarSources } from './sources'

/** The calendars beside the view. What was read stays when reading it again, or a
 *  further page, fails: a calendar's dialog open over it lives in its row. */
export function CalendarSources({
  sources: { calendars, spaces, groups },
  hidden,
  onToggle,
}: {
  sources: ReturnType<typeof useCalendarSources>
  hidden: ReadonlySet<string>
  onToggle: (calendarId: string) => void
}) {
  if (calendars.isPending || spaces.isPending) return <LoadingState rows={3} />
  if (calendars.isError && calendars.items.length === 0) {
    return <ErrorState error={calendars.error} onRetry={calendars.refetch} />
  }
  return (
    <div className="flex flex-col gap-3">
      {spaces.isError && <ErrorState error={spaces.error} onRetry={spaces.refetch} />}
      <CalendarList groups={groups} hidden={hidden} onToggle={onToggle} />
      {calendars.isError && (
        <ErrorState
          error={calendars.error}
          onRetry={calendars.moreError ? calendars.loadMore : calendars.refetch}
        />
      )}
    </div>
  )
}
