import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { useMe } from '@/features/auth/queries'
import { SwitchedOff } from '@/features/shared/help/SwitchedOff'
import { ErrorState, LoadingState } from '@/features/shared/states'
import type { Space } from '@/lib/api'
import { driveAbilities } from '../abilities'
import { DriveLinks } from '../links/DriveLinks'
import { useSpaceDriveAccount } from '../queries'
import { spaceTarget } from '../target'
import { AccountRow } from './AccountRow'
import { ConnectDrive } from './ConnectDrive'

/** „Google Drive“ on a team or open space's page: its connection (one at most) and the
 *  files linked to the space itself. The moderation connects, connects again and
 *  disconnects (`drive.moderate`, connecting also `drive.connect`); everyone who reads
 *  the space sees whether it is connected and, before connecting, what that opens. */
export function SpaceDriveAccount({ space }: { space: Space }) {
  const { t } = useTranslation()
  const id = useId()
  const me = useMe()
  const abilities = driveAbilities(me, space.my_role)
  const shown = space.kind !== 'personal' && abilities.read
  const account = useSpaceDriveAccount(space.id, { enabled: shown })
  if (!shown) return null
  return (
    <section aria-labelledby={`${id}-title`} className="mt-8 flex flex-col gap-3">
      <div>
        <h3 id={`${id}-title`} className="text-base font-semibold">
          {t('drive.space.title')}
        </h3>
        <p className="text-sm text-muted-foreground">{t('drive.space.who')}</p>
      </div>
      {account.isPending ? (
        <LoadingState rows={1} />
      ) : account.isError ? (
        <ErrorState error={account.error} onRetry={() => void account.refetch()} />
      ) : account.data ? (
        <ul className="flex flex-col rounded-md border">
          <AccountRow
            account={account.data}
            manages={abilities.moderate}
            reconnects={abilities.moderate && abilities.connect}
          />
        </ul>
      ) : (
        <>
          <p className="text-sm text-muted-foreground">{t('drive.space.none')}</p>
          {abilities.moderate && abilities.connect && <ConnectDrive spaceId={space.id} />}
          {!abilities.connect && <SwitchedOff area="drive" />}
        </>
      )}
      <DriveLinks
        target={spaceTarget(space.id)}
        role={space.my_role}
        editable={abilities.moderate}
      />
    </section>
  )
}
