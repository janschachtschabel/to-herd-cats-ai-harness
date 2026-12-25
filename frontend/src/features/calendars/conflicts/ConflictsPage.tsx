import { Link } from '@tanstack/react-router'
import { useRef } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  EmptyState,
  ErrorState,
  LoadingState,
  LoadMore,
  PageHeader,
} from '@/features/shared/states'
import { PageFocus } from '../focus'
import { ConflictCard } from './ConflictCard'
import { useConflicts } from './queries'

/** „Konflikte beim Abgleich“ (`/calendar/conflicts`): where both sides changed an event,
 *  the provider's version won and mine stays here 30 days to read, never to restore.
 *  Once one is dismissed, the focus goes to the next card's heading (else the one
 *  before, else the page's; R17-6). */
export function ConflictsPage() {
  const { t } = useTranslation()
  const conflicts = useConflicts()
  const heading = useRef<HTMLHeadingElement>(null)
  const headings = useRef(new Map<string, HTMLHeadingElement>())
  const focusAfter = (id: string) => {
    const ids = conflicts.items.map((c) => c.id)
    const at = ids.indexOf(id)
    const next = ids[at + 1] ?? ids[at - 1]
    const target = next ? headings.current.get(next) : undefined
    ;(target ?? heading.current)?.focus()
  }
  return (
    <PageFocus.Provider value={heading}>
      <div className="flex flex-col gap-4">
        <PageHeader
          headingRef={heading}
          title={t('calendar.conflicts.title')}
          description={t('calendar.conflicts.description')}
          actions={
            <Button variant="outline" asChild>
              <Link to="/calendar/accounts">{t('calendar.conflicts.toAccounts')}</Link>
            </Button>
          }
        />
        {conflicts.isPending ? (
          <LoadingState rows={2} />
        ) : conflicts.isError && !conflicts.moreError ? (
          <ErrorState error={conflicts.error} onRetry={conflicts.refetch} />
        ) : conflicts.items.length === 0 ? (
          <EmptyState text={t('calendar.conflicts.empty')} />
        ) : (
          <>
            <div className="card-grid items-start gap-4 [--card-min:30rem]">
              {conflicts.items.map((conflict) => (
                <ConflictCard
                  key={conflict.id}
                  conflict={conflict}
                  headingRef={(element) => {
                    if (element) headings.current.set(conflict.id, element)
                    else headings.current.delete(conflict.id)
                  }}
                  onDone={() => focusAfter(conflict.id)}
                />
              ))}
            </div>
            <LoadMore
              hasMore={conflicts.hasMore}
              loading={conflicts.loadingMore}
              error={conflicts.moreError}
              onLoad={conflicts.loadMore}
            />
          </>
        )}
      </div>
    </PageFocus.Provider>
  )
}
