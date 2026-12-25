import { Trash2 } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { ErrorState, LoadingState, LoadMore } from '@/features/shared/states'
import { formatDateTime } from '@/lib/format'
import { useConnections, useEndConnection, type Connection } from './queries'

/** My connected vaults with their space and last use; ending one asks first. */
export function ConnectionList() {
  const { t } = useTranslation()
  const rows = useConnections()
  const end = useEndConnection()
  const [ending, setEnding] = useState<Connection | null>(null)
  return (
    <section className="flex min-w-0 flex-col gap-2">
      <h3 className="font-semibold">{t('wiki.obsidian.list')}</h3>
      {rows.isPending ? (
        <LoadingState rows={2} />
      ) : rows.isError ? (
        <ErrorState error={rows.error} onRetry={rows.refetch} />
      ) : rows.items.length === 0 ? (
        <p className="text-sm text-muted-foreground">{t('wiki.obsidian.empty')}</p>
      ) : (
        <>
          {rows.items.map((row) => (
            <Row key={row.id} row={row} onEnd={() => setEnding(row)} />
          ))}
          <LoadMore
            hasMore={rows.hasMore}
            loading={rows.loadingMore}
            error={rows.moreError}
            onLoad={rows.loadMore}
          />
        </>
      )}
      <ConfirmDialog
        open={ending !== null}
        onOpenChange={(next) => {
          if (!next) setEnding(null)
          end.reset()
        }}
        title={t('wiki.obsidian.endTitle')}
        text={t('wiki.obsidian.endText', { name: ending?.name ?? '' })}
        confirmLabel={t('wiki.obsidian.end')}
        destructive
        pending={end.isPending}
        error={end.error}
        onConfirm={() => ending && end.mutate(ending.id, { onSuccess: () => setEnding(null) })}
      />
    </section>
  )
}

function Row({ row, onEnd }: { row: Connection; onEnd: () => void }) {
  const { t, i18n } = useTranslation()
  const when = (value: string) => formatDateTime(value, i18n.language)
  return (
    <article aria-label={row.name} className="flex flex-col gap-2 rounded-lg border p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="min-w-0 font-medium break-words">{row.name}</h4>
        {row.revoked_at ? (
          <Badge variant="destructive">{t('wiki.obsidian.ended')}</Badge>
        ) : (
          <Button
            type="button"
            size="sm"
            variant="outline"
            aria-label={t('wiki.obsidian.endNamed', { name: row.name })}
            onClick={onEnd}
          >
            <Trash2 aria-hidden />
            {t('wiki.obsidian.end')}
          </Button>
        )}
      </div>
      <dl className="grid gap-x-6 gap-y-1 text-sm sm:grid-cols-3">
        <Fact label={t('wiki.obsidian.space')}>{row.space_name}</Fact>
        <Fact label={t('wiki.obsidian.created')}>{when(row.created_at)}</Fact>
        <Fact label={t('wiki.obsidian.lastUsed')}>
          {row.last_used_at ? when(row.last_used_at) : t('wiki.obsidian.never')}
        </Fact>
      </dl>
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
