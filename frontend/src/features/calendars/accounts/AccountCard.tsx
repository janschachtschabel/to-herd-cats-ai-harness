import { useId, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { SaveError } from '@/features/shared/forms'
import { formatDateTime } from '@/lib/format'
import { useViewerZone } from '../zone'
import { AccessDialog } from './AccessDialog'
import { CopyTarget } from './CopyTarget'
import { LinkList } from './LinkList'
import { LinkPicker } from './LinkPicker'
import { useAccountMutations } from './mutations'
import { useLinks, type Account } from './queries'
import { ReleaseDialog } from './ReleaseDialog'
import { offers, stateOf, stateText } from './state'

/** One account: where it goes (provider and host, never the user name), how it
 *  stands and why, when it is due, what may be done with it, and its linked
 *  calendars with the target for invitations. */
export function AccountCard({
  account,
  title,
  syncing,
}: {
  account: Account
  /** Its title among her accounts (`state.accountTitles`). */
  title: string
  syncing: boolean
}) {
  const { t, i18n } = useTranslation()
  const id = useId()
  const zone = useViewerZone()
  const state = stateOf(account)
  const can = offers(state, syncing, account.provider)
  const { state: said, why } = stateText(t, account)
  const links = useLinks(account)
  const { syncNow, pause, consent, reload } = useAccountMutations()
  const [open, setOpen] = useState<'password' | 'disconnect' | 'pick' | null>(null)
  const show = (which: typeof open) => (next: boolean) => setOpen(next ? which : null)
  const failure = syncNow.error ?? pause.error ?? consent.error
  const running = state === 'active' || state === 'failing'
  const heading = useRef<HTMLHeadingElement>(null)
  return (
    <section aria-labelledby={`${id}-title`} className="flex flex-col gap-3 rounded-lg border p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <h2
            id={`${id}-title`}
            ref={heading}
            tabIndex={-1}
            className="text-base font-semibold break-words outline-none"
          >
            {title}
          </h2>
          <p className="text-sm">
            <span className="font-medium">{said}</span>
          </p>
          {why && <p className="text-sm text-muted-foreground">{why}</p>}
          {running && (
            <p className="text-xs text-muted-foreground">
              {t('calendar.accounts.nextSync', {
                when: formatDateTime(account.next_sync_at, i18n.language, zone),
              })}
            </p>
          )}
        </div>
        <div className="flex flex-wrap gap-2">
          {can.syncNow && (
            <Button
              size="sm"
              disabled={syncNow.isPending}
              onClick={() => syncNow.mutate(account.id)}
            >
              {t('calendar.accounts.syncNow')}
            </Button>
          )}
          {can.consent && (
            <Button
              size="sm"
              disabled={consent.isPending}
              onClick={() => consent.mutate(account.id)}
            >
              {state === 'consent'
                ? t('calendar.accounts.consentAction')
                : t('calendar.accounts.reconnect')}
            </Button>
          )}
          {can.pick && (
            <Button size="sm" variant="outline" onClick={() => setOpen('pick')}>
              {t('calendar.accounts.pick')}
            </Button>
          )}
          {can.pause && (
            <Button
              size="sm"
              variant="outline"
              disabled={pause.isPending}
              onClick={() => pause.mutate({ account, paused: true })}
            >
              {t('calendar.accounts.pause')}
            </Button>
          )}
          {can.resume && (
            <Button
              size="sm"
              variant="outline"
              disabled={pause.isPending}
              onClick={() => pause.mutate({ account, paused: false })}
            >
              {t('calendar.accounts.resume')}
            </Button>
          )}
          {can.password && (
            <Button size="sm" variant="outline" onClick={() => setOpen('password')}>
              {t('calendar.accounts.password')}
            </Button>
          )}
          <Button size="sm" variant="outline" onClick={() => setOpen('disconnect')}>
            {t('calendar.accounts.disconnect')}
          </Button>
        </div>
      </div>
      <SaveError
        error={failure}
        onReload={() => {
          syncNow.reset()
          pause.reset()
          consent.reset()
          reload()
        }}
      />
      <LinkList
        links={links}
        syncing={syncing}
        heading={heading}
        copyLinkId={account.copy_link_id}
      />
      {links.data && (links.data.length > 0 || account.copy_link_id) && (
        <CopyTarget account={account} links={links.data} syncing={syncing} />
      )}
      {can.password && (
        <AccessDialog
          account={account}
          open={open === 'password'}
          onOpenChange={show('password')}
        />
      )}
      {can.pick && (
        <LinkPicker accountId={account.id} open={open === 'pick'} onOpenChange={show('pick')} />
      )}
      <ReleaseDialog
        target={{
          kind: 'account',
          id: account.id,
          provider: account.provider,
          copies: account.copy_link_id !== null,
        }}
        open={open === 'disconnect'}
        onOpenChange={show('disconnect')}
      />
    </section>
  )
}
