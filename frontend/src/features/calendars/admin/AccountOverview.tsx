import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import {
  Table,
  TableBody,
  TableCaption,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { ErrorState, LoadingState, LoadMore } from '@/features/shared/states'
import { formatDateTime } from '@/lib/format'
import { providerName, stateText } from '../accounts/state'
import { useViewerZone } from '../zone'
import { useAdminCalendar, type AccountOverview as Row } from './appsQueries'

/** „Verbundene Konten“: every account of the organisation with its person, provider,
 *  state (and why, in words), failures in a row, next sync and how many links and
 *  conflicts it holds; never an origin, a login, a calendar's name or content. */
export function AccountOverview() {
  const { t } = useTranslation()
  const id = useId()
  const { overview } = useAdminCalendar()
  return (
    <section aria-labelledby={`${id}-title`} className="flex flex-col gap-3 rounded-lg border p-4">
      <div>
        <h2 id={`${id}-title`} className="text-base font-semibold">
          {t('calendar.admin.overview.title')}
        </h2>
        <p className="text-sm text-muted-foreground">{t('calendar.admin.overview.hint')}</p>
      </div>
      {overview.isPending ? (
        <LoadingState rows={2} />
      ) : overview.isError ? (
        <ErrorState error={overview.error} onRetry={() => void overview.refetch()} />
      ) : overview.items.length === 0 ? (
        <p className="text-sm text-muted-foreground">{t('calendar.admin.overview.empty')}</p>
      ) : (
        <Table>
          <TableCaption className="sr-only">{t('calendar.admin.overview.title')}</TableCaption>
          <TableHeader>
            <TableRow>
              <TableHead>{t('calendar.admin.overview.person')}</TableHead>
              <TableHead>{t('calendar.admin.overview.provider')}</TableHead>
              <TableHead>{t('calendar.admin.overview.state')}</TableHead>
              <TableHead>{t('calendar.admin.overview.nextSync')}</TableHead>
              <TableHead className="text-right">{t('calendar.admin.overview.links')}</TableHead>
              <TableHead className="text-right">{t('calendar.admin.overview.conflicts')}</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {overview.items.map((row) => (
              <OverviewRow key={row.id} row={row} />
            ))}
          </TableBody>
        </Table>
      )}
      <LoadMore
        hasMore={overview.hasMore}
        loading={overview.loadingMore}
        error={overview.moreError}
        onLoad={overview.loadMore}
      />
    </section>
  )
}

function OverviewRow({ row }: { row: Row }) {
  const { t, i18n } = useTranslation()
  const zone = useViewerZone()
  const { state, why } = stateText(t, row)
  return (
    <TableRow>
      <TableCell className="font-medium">{row.user_name}</TableCell>
      <TableCell>{providerName(row.provider)}</TableCell>
      <TableCell className="whitespace-normal">
        <span>{state}</span>
        {why && <span className="block text-xs text-muted-foreground">{why}</span>}
        {row.failures > 0 && (
          <span className="block text-xs text-muted-foreground">
            {t('calendar.admin.overview.failures', { count: row.failures })}
          </span>
        )}
      </TableCell>
      <TableCell>
        {row.state === 'active' || row.state === 'failing'
          ? formatDateTime(row.next_sync_at, i18n.language, zone)
          : '–'}
      </TableCell>
      <TableCell className="text-right tabular-nums">{row.links}</TableCell>
      <TableCell className="text-right tabular-nums">{row.conflicts}</TableCell>
    </TableRow>
  )
}
