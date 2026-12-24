import { Plus } from 'lucide-react'
import { useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { ErrorState, LoadingState, LoadMore } from '@/features/shared/states'
import { useCalendarSources } from '../sources'
import { CreateFeedForm } from './CreateFeedForm'
import { FeedRow } from './FeedRow'
import { FeedSecret } from './FeedSecret'
import { useFeeds, useRevokeFeed, type CreatedFeed, type Feed } from './queries'

/** My feeds for other calendar apps (`calendar.feed`): the list with last use, a new
 *  feed (its token shown once), revoking. Feeds hold calendars of one's own spaces
 *  (never another space reached by naming it), so the choice is one's own list.
 *  Closing the dialog (Escape, outside, its close button) while a new token is shown
 *  asks first: the token is never shown again. */
export function FeedsDialog({
  open,
  onOpenChange,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const [created, setCreated] = useState<CreatedFeed | null>(null)
  const [leaving, setLeaving] = useState(false)
  const close = () => {
    setCreated(null)
    setLeaving(false)
    onOpenChange(false)
  }
  return (
    <>
      <Dialog
        open={open}
        onOpenChange={(next) => {
          if (next) onOpenChange(true)
          else if (created) setLeaving(true)
          else close()
        }}
      >
        <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-2xl">
          <DialogHeader>
            <DialogTitle>{t('calendar.feeds.title')}</DialogTitle>
            <DialogDescription>{t('calendar.feeds.description')}</DialogDescription>
          </DialogHeader>
          {open && <FeedsPanel created={created} onCreated={setCreated} />}
        </DialogContent>
      </Dialog>
      <ConfirmDialog
        open={leaving}
        onOpenChange={setLeaving}
        title={t('calendar.feeds.secret.leaveTitle')}
        text={t('calendar.feeds.secret.leaveText')}
        confirmLabel={t('calendar.feeds.secret.leave')}
        pending={false}
        error={null}
        onConfirm={close}
      />
    </>
  )
}

function FeedsPanel({
  created,
  onCreated: setCreated,
}: {
  created: CreatedFeed | null
  onCreated: (feed: CreatedFeed | null) => void
}) {
  const { t } = useTranslation()
  const feeds = useFeeds()
  const sources = useCalendarSources(undefined)
  const revoke = useRevokeFeed()
  const [creating, setCreating] = useState(false)
  const [revoking, setRevoking] = useState<Feed | null>(null)
  const calendars = useMemo(
    () =>
      sources.groups.flatMap((group) =>
        group.calendars.map((calendar) => ({ id: calendar.id, label: calendar.label })),
      ),
    [sources.groups],
  )
  const labelOf = (feed: Feed) =>
    feed.calendar_id === null
      ? t('calendar.feeds.mine')
      : (sources.infos.get(feed.calendar_id)?.label ?? t('calendar.event.otherCalendar'))

  return (
    <div className="flex min-w-0 flex-col gap-4">
      {created ? (
        <FeedSecret feed={created} onDone={() => setCreated(null)} />
      ) : creating ? (
        <CreateFeedForm
          calendars={calendars}
          onCancel={() => setCreating(false)}
          onCreated={(feed) => {
            setCreating(false)
            setCreated(feed)
          }}
        />
      ) : (
        <div>
          <Button type="button" onClick={() => setCreating(true)}>
            <Plus aria-hidden />
            {t('calendar.feeds.create')}
          </Button>
        </div>
      )}
      {feeds.isPending ? (
        <LoadingState rows={2} />
      ) : feeds.isError && !feeds.moreError ? (
        <ErrorState error={feeds.error} onRetry={feeds.refetch} />
      ) : feeds.items.length === 0 ? (
        <p className="text-sm text-muted-foreground">{t('calendar.feeds.empty')}</p>
      ) : (
        <div className="flex flex-col gap-2">
          {feeds.items.map((feed) => (
            <FeedRow
              key={feed.id}
              feed={feed}
              label={labelOf(feed)}
              onRevoke={() => setRevoking(feed)}
            />
          ))}
          <LoadMore
            hasMore={feeds.hasMore}
            loading={feeds.loadingMore}
            error={feeds.moreError}
            onLoad={feeds.loadMore}
          />
        </div>
      )}
      <ConfirmDialog
        open={revoking !== null}
        onOpenChange={(next) => {
          if (!next) setRevoking(null)
          revoke.reset()
        }}
        title={t('calendar.feeds.revokeTitle')}
        text={t('calendar.feeds.revokeText', { name: revoking ? labelOf(revoking) : '' })}
        confirmLabel={t('calendar.feeds.revoke')}
        destructive
        pending={revoke.isPending}
        error={revoke.error}
        onConfirm={() =>
          revoking && revoke.mutate(revoking.id, { onSuccess: () => setRevoking(null) })
        }
      />
    </div>
  )
}
