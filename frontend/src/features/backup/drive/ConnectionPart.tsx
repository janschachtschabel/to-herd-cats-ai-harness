import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { SaveError } from '@/features/shared/forms'
import {
  useConnect,
  useDisconnect,
  useReloadDrive,
  type BackupDrive,
  type Copying,
} from './queries'

/** Connecting a Google account, connecting it again once Google refused, letting it go:
 *  the copies already there stay. */
export function ConnectionPart({
  app,
  copying,
  problem,
}: {
  app: BackupDrive['app']
  copying: Copying | null
  problem: boolean
}) {
  const { t } = useTranslation()
  const connect = useConnect()
  const disconnect = useDisconnect()
  const reload = useReloadDrive()
  const [asking, setAsking] = useState(false)
  if (!app && !copying?.connected) return null
  const active = copying?.connected && copying.state === 'active'
  const unreadable = copying !== null && !copying.key_readable
  return (
    <div className="flex flex-col gap-2">
      {!active && (
        <p className="text-sm">
          {copying?.connected
            ? t('backup.drive.connection.waiting')
            : t('backup.drive.connection.none')}
        </p>
      )}
      <div className="flex flex-wrap gap-2">
        {!active && app && (
          <Button
            disabled={problem || unreadable || connect.isPending}
            onClick={() => connect.mutate()}
          >
            {copying?.connected
              ? t('backup.drive.connection.again')
              : t('backup.drive.connection.connect')}
          </Button>
        )}
        {copying?.connected && (
          <Button variant="outline" onClick={() => setAsking(true)}>
            {t('backup.drive.connection.disconnectOpen')}
          </Button>
        )}
      </div>
      <SaveError error={connect.error} onReload={() => connect.reset()} />
      {copying && (
        <ConfirmDialog
          open={asking}
          onOpenChange={(open) => {
            setAsking(open)
            if (!open) disconnect.reset()
          }}
          title={t('backup.drive.connection.disconnectTitle')}
          text={t('backup.drive.connection.disconnectText')}
          confirmLabel={t('backup.drive.connection.disconnect')}
          destructive
          pending={disconnect.isPending}
          error={disconnect.error}
          errorView={
            <SaveError
              error={disconnect.error}
              onReload={() => {
                disconnect.reset()
                reload()
              }}
            />
          }
          onConfirm={() =>
            disconnect.mutate(copying.version, { onSuccess: () => setAsking(false) })
          }
        />
      )}
    </div>
  )
}
