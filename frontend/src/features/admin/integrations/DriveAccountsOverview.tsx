import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { stateText, whyText } from '@/features/drive/accounts/words'
import { useSpaces } from '@/features/spaces/queries'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { ErrorState, LoadingState, LoadMore } from '@/features/shared/states'
import { useAdminDrive, useAdminDriveMutations, type AdminDriveAccount } from './queries'

/** Every Drive connection of the organisation, without content (decision 3): whose it
 *  is (a person's, or a space's by name where the space is listed for her), its name
 *  and state; „Trennen“ revokes it at Google without reading anything (audited). */
export function DriveAccountsOverview() {
  const { t } = useTranslation()
  const id = useId()
  const { accounts } = useAdminDrive()
  const spaces = new Map(useSpaces().items.map((space) => [space.id, space.name]))
  return (
    <section
      aria-labelledby={`${id}-title`}
      className="flex max-w-2xl flex-col gap-3 rounded-lg border p-4"
    >
      <div>
        <h2 id={`${id}-title`} className="text-base font-semibold">
          {t('drive.admin.accounts.title')}
        </h2>
        <p className="text-sm text-muted-foreground">{t('drive.admin.accounts.hint')}</p>
      </div>
      {accounts.isPending ? (
        <LoadingState rows={2} />
      ) : accounts.isError ? (
        <ErrorState error={accounts.error} onRetry={() => void accounts.refetch()} />
      ) : accounts.items.length === 0 ? (
        <p className="text-sm text-muted-foreground">{t('drive.admin.accounts.empty')}</p>
      ) : (
        <ul className="flex flex-col divide-y rounded-md border">
          {accounts.items.map((account) => (
            <AccountItem
              key={account.id}
              account={account}
              owner={
                account.space_id
                  ? t('drive.admin.accounts.space', {
                      name: spaces.get(account.space_id) ?? t('drive.admin.accounts.aSpace'),
                    })
                  : t('drive.admin.accounts.person')
              }
            />
          ))}
        </ul>
      )}
      <LoadMore
        hasMore={accounts.hasMore}
        loading={accounts.loadingMore}
        error={accounts.moreError}
        onLoad={accounts.loadMore}
      />
    </section>
  )
}

function AccountItem({ account, owner }: { account: AdminDriveAccount; owner: string }) {
  const { t } = useTranslation()
  const { disconnect } = useAdminDriveMutations()
  const [asking, setAsking] = useState(false)
  const why = whyText(t, account)
  return (
    <li aria-label={account.label} className="flex flex-wrap items-start justify-between gap-2 p-3">
      <div className="min-w-0 text-sm">
        <p className="font-medium break-words">{account.label}</p>
        <p className="text-xs text-muted-foreground">
          {owner} · {stateText(t, account)}
        </p>
        {why && <p className="text-xs text-muted-foreground">{why}</p>}
      </div>
      <Button size="sm" variant="outline" onClick={() => setAsking(true)}>
        {t('drive.admin.accounts.disconnect')}
      </Button>
      <ConfirmDialog
        open={asking}
        onOpenChange={(open) => {
          setAsking(open)
          if (!open) disconnect.reset()
        }}
        title={t('drive.admin.accounts.disconnectTitle', { label: account.label })}
        text={t('drive.admin.accounts.disconnectText')}
        confirmLabel={t('drive.admin.accounts.disconnect')}
        destructive
        pending={disconnect.isPending}
        error={disconnect.error}
        onConfirm={() => disconnect.mutate(account, { onSuccess: () => setAsking(false) })}
      />
    </li>
  )
}
