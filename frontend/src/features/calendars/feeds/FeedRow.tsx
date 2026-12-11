import { Trash2 } from 'lucide-react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { formatDateTime } from '@/lib/format'
import type { Feed } from './queries'

/** One of my feeds: what it holds (`label`: its calendar's name, „Meine Termine“, or
 *  „Kalender“ for one the list no longer holds), in full or busy only, its dates, and
 *  revoking it while it works. */
export function FeedRow({
  feed,
  label,
  onRevoke,
}: {
  feed: Feed
  label: string
  onRevoke: () => void
}) {
  const { t, i18n } = useTranslation()
  const when = (value: string) => formatDateTime(value, i18n.language)
  return (
    <article aria-label={label} className="flex flex-col gap-2 rounded-lg border p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="min-w-0 font-medium break-words">{label}</h4>
        <span className="flex flex-wrap gap-1">
          <Badge variant="outline">
            {feed.busy_only ? t('calendar.feeds.busyOnly') : t('calendar.feeds.full')}
          </Badge>
          {feed.revoked_at && <Badge variant="destructive">{t('calendar.feeds.revoked')}</Badge>}
        </span>
      </div>
      <dl className="grid gap-x-6 gap-y-1 text-sm sm:grid-cols-2">
        <Fact label={t('calendar.feeds.created')}>{when(feed.created_at)}</Fact>
        <Fact label={t('calendar.feeds.lastUsed')}>
          {feed.last_used_at ? when(feed.last_used_at) : t('calendar.feeds.never')}
        </Fact>
      </dl>
      {feed.revoked_at ? (
        <p className="text-sm text-muted-foreground">
          {t('calendar.feeds.revokedAt', { when: when(feed.revoked_at) })}
        </p>
      ) : (
        <div>
          <Button
            type="button"
            size="sm"
            variant="outline"
            aria-label={t('calendar.feeds.revokeNamed', { name: label })}
            onClick={onRevoke}
          >
            <Trash2 aria-hidden />
            {t('calendar.feeds.revokeShort')}
          </Button>
        </div>
      )}
    </article>
  )
}

function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="min-w-0">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="break-words">{children}</dd>
    </div>
  )
}
