import { useTranslation } from 'react-i18next'
import { EmptyState, ErrorState, LoadMore, LoadingState } from '@/features/shared/states'
import { cn } from '@/lib/utils'
import { addressList } from '../format'
import { useDrafts } from '../queries'

/** A mailbox's drafts (not discarded), newest first, each with its state. */
export function DraftList({
  mailboxId,
  selected,
  onOpen,
}: {
  mailboxId: string
  selected: string | null
  onOpen: (draftId: string) => void
}) {
  const { t } = useTranslation()
  const drafts = useDrafts(mailboxId)
  if (drafts.isPending) return <LoadingState rows={3} />
  if (drafts.isError) {
    return <ErrorState error={drafts.error} onRetry={() => void drafts.refetch()} />
  }
  if (drafts.items.length === 0) return <EmptyState text={t('mail.drafts.empty')} />
  return (
    <div>
      <ul aria-label={t('mail.drafts.label')} className="flex flex-col divide-y rounded-md border">
        {drafts.items.map((draft) => (
          <li key={draft.id}>
            <button
              type="button"
              aria-current={draft.id === selected ? 'true' : undefined}
              onClick={() => onOpen(draft.id)}
              className={cn(
                'flex w-full flex-col gap-0.5 px-3 py-2 text-left hover:bg-accent',
                draft.id === selected && 'bg-accent',
              )}
            >
              <span className="flex justify-between gap-2 text-sm">
                <span className="truncate">{draft.subject || t('mail.drafts.noSubject')}</span>
                <span className="shrink-0 text-xs text-muted-foreground">
                  {t(`mail.state.${draft.state}`)}
                </span>
              </span>
              <span className="truncate text-xs text-muted-foreground">
                {draft.to.length > 0 ? addressList(draft.to) : t('mail.drafts.noRecipient')}
              </span>
            </button>
          </li>
        ))}
      </ul>
      <LoadMore
        hasMore={drafts.hasMore}
        loading={drafts.loadingMore}
        error={drafts.moreError}
        onLoad={drafts.loadMore}
      />
    </div>
  )
}
