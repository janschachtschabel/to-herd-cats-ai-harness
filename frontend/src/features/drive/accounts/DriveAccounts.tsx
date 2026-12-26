import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { useMe } from '@/features/auth/queries'
import { SwitchedOff } from '@/features/shared/help/SwitchedOff'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { driveAbilities } from '../abilities'
import { useDriveAccounts, type DriveAccount } from '../queries'
import { AccountRow } from './AccountRow'
import { ConnectDrive } from './ConnectDrive'

/** „Switched off“ is said only where it is true for her: a connection of hers rests by
 *  the switch (a guest's do not, review M11 R7-5). */
function restsBySwitch(mine: readonly DriveAccount[]): boolean {
  return mine.some((account) => account.state === 'paused' && account.pause_code === 'switch_off')
}

/** At most three connections a person (the server counts them again). */
export const MAX_OWN = 3

/** „Google Drive“ in the profile: her own connections. Without `drive.connect` (a
 *  guest, or Drive switched off) nothing is offered but letting go of what she has;
 *  with none (or none read) and no right, only who manages Drive is told it is off. */
export function DriveAccounts() {
  const { t } = useTranslation()
  const id = useId()
  const abilities = driveAbilities(useMe(), null)
  const accounts = useDriveAccounts()
  const mine = (accounts.data ?? []).filter((account) => account.ownership === 'person')
  if (!abilities.connect && mine.length === 0) {
    // Only who can switch it on is told that it is off (review row P4, B13).
    if (!abilities.manage) return null
    return (
      <section aria-labelledby={`${id}-title`} className="mt-8 flex flex-col gap-3 border-t pt-6">
        <h2 id={`${id}-title`} className="text-base font-semibold">
          {t('drive.accounts.title')}
        </h2>
        <SwitchedOff area="drive" />
      </section>
    )
  }
  return (
    <section aria-labelledby={`${id}-title`} className="mt-8 flex flex-col gap-3 border-t pt-6">
      <div>
        <h2 id={`${id}-title`} className="text-base font-semibold">
          {t('drive.accounts.title')}
        </h2>
        <p className="text-sm text-muted-foreground">
          {abilities.connect
            ? t('drive.accounts.hint')
            : restsBySwitch(mine)
              ? t('drive.accounts.off')
              : t('drive.accounts.noConnect')}
        </p>
      </div>
      {accounts.isPending ? (
        <LoadingState rows={1} />
      ) : accounts.isError ? (
        <ErrorState error={accounts.error} onRetry={() => void accounts.refetch()} />
      ) : mine.length === 0 ? (
        <p className="text-sm text-muted-foreground">{t('drive.accounts.empty')}</p>
      ) : (
        <ul className="flex flex-col divide-y rounded-md border">
          {mine.map((account) => (
            <AccountRow key={account.id} account={account} manages reconnects={abilities.connect} />
          ))}
        </ul>
      )}
      {abilities.connect && !accounts.isPending && mine.length < MAX_OWN && <ConnectDrive />}
    </section>
  )
}
