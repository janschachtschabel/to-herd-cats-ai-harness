import { Link as RouterLink } from '@tanstack/react-router'
import { Plus } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { SwitchedOff } from '@/features/shared/help/SwitchedOff'
import { Button } from '@/components/ui/button'
import { usePermission } from '@/features/auth/queries'
import type { OAuthStatus } from '@/features/mcp/display'
import { cn } from '@/lib/utils'
import { EmptyState, ErrorState, LoadingState, PageHeader } from '@/features/shared/states'
import { PageFocus } from '../focus'
import { AccountCard } from './AccountCard'
import { ConnectDialog } from './ConnectDialog'
import { useAccounts } from './queries'
import { accountTitles } from './state'

/** „Verbundene Kalender“ (`/calendar/accounts`, also where Google's consent comes back
 *  with `status`): my accounts, their state and linked calendars. Connecting, choosing
 *  calendars and syncing need `calendar.sync` (`/auth/me`); accounts kept while it is
 *  off are shown so they can be let go. The consent's `status` is kept on the page
 *  and taken out of the address once shown (`onStatusShown`), so a reload or bookmark
 *  does not say it again (R17-10). */
export function AccountsPage({
  status,
  onStatusShown,
}: {
  status?: OAuthStatus | undefined
  onStatusShown?: () => void
}) {
  const { t } = useTranslation()
  const syncing = usePermission('calendar.sync')
  const accounts = useAccounts()
  const [connecting, setConnecting] = useState(false)
  const [note] = useState(status)
  useEffect(() => {
    if (status) onStatusShown?.()
  }, [status, onStatusShown])
  const items = accounts.data ?? []
  const titles = accountTitles(items)
  const heading = useRef<HTMLHeadingElement>(null)
  return (
    <PageFocus.Provider value={heading}>
      <div className="flex flex-col gap-4">
        <PageHeader
          headingRef={heading}
          title={t('calendar.accounts.title')}
          description={t('calendar.accounts.description')}
          actions={
            <>
              <Button variant="outline" asChild>
                <RouterLink to="/calendar/conflicts">
                  {t('calendar.accounts.toConflicts')}
                </RouterLink>
              </Button>
              {syncing && (
                <Button onClick={() => setConnecting(true)}>
                  <Plus aria-hidden />
                  {t('calendar.accounts.connect')}
                </Button>
              )}
            </>
          }
        />
        {note && <ConsentNote status={note} />}
        {accounts.isPending ? (
          <LoadingState rows={2} />
        ) : accounts.isError ? (
          <ErrorState error={accounts.error} onRetry={() => void accounts.refetch()} />
        ) : (
          <>
            {!syncing &&
              (items.length === 0 ? (
                <SwitchedOff area="calendarSync" />
              ) : (
                <p className="text-sm text-muted-foreground">{t('calendar.accounts.syncOff')}</p>
              ))}
            {syncing && items.length === 0 && <EmptyState text={t('calendar.accounts.empty')} />}
            <div className="card-grid items-start gap-4 [--card-min:30rem]">
              {items.map((account) => (
                <AccountCard
                  key={account.id}
                  account={account}
                  title={titles.get(account.id) ?? ''}
                  syncing={syncing}
                />
              ))}
            </div>
          </>
        )}
        {syncing && <ConnectDialog open={connecting} onOpenChange={setConnecting} />}
      </div>
    </PageFocus.Provider>
  )
}

/** How Google's consent ended, in words (the API's fixed words). */
function ConsentNote({ status }: { status: OAuthStatus }) {
  const { t } = useTranslation()
  const ok = status === 'connected'
  return (
    <p
      role={ok ? 'status' : 'alert'}
      className={cn(
        'rounded-lg border p-3 text-sm',
        !ok && 'border-destructive/50 text-destructive',
      )}
    >
      {t(`calendar.accounts.consent.${status}`)}
    </p>
  )
}
