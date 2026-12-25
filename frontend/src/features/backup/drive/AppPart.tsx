import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Callback } from '@/features/admin/oidc/Callback'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { SaveError } from '@/features/shared/forms'
import { AppForm } from './AppForm'
import { AppSecretForm } from './AppSecretForm'
import { useReloadDrive, useRemoveApp, type BackupDrive } from './queries'

/** The Google app (OAuth client) the copies go through, with the redirect address to
 *  register at Google. Its secret can be entered anew at any time (after a restore under
 *  another HERD_SECRET_KEY nobody can read the stored one); it cannot be taken away while an account is connected. */
export function AppPart({ app, connected }: { app: BackupDrive['app']; connected: boolean }) {
  const { t } = useTranslation()
  const [creating, setCreating] = useState(false)
  const [changing, setChanging] = useState(false)
  const [asking, setAsking] = useState(false)
  const remove = useRemoveApp()
  const reload = useReloadDrive()
  return (
    <div className="flex flex-col gap-2 border-t pt-4 first:border-t-0 first:pt-0">
      <h3 className="font-medium">{t('backup.drive.app.title')}</h3>
      {app ? (
        <>
          <p className="text-xs break-all text-muted-foreground">
            {t('backup.drive.app.clientId', { id: app.client_id })}
          </p>
          <Callback url={app.callback_url} copyLabel={t('backup.drive.app.copy')} />
          <div className="flex flex-wrap gap-2">
            <Button size="sm" variant="outline" onClick={() => setChanging(true)}>
              {t('backup.drive.app.secretOpen')}
            </Button>
            {!connected && (
              <Button size="sm" variant="outline" onClick={() => setAsking(true)}>
                {t('backup.drive.app.removeOpen')}
              </Button>
            )}
          </div>
          <Dialog open={changing} onOpenChange={setChanging}>
            <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-md">
              <DialogHeader>
                <DialogTitle>{t('backup.drive.app.secretTitle')}</DialogTitle>
                <DialogDescription>{t('backup.drive.app.secretText')}</DialogDescription>
              </DialogHeader>
              {changing && (
                <AppSecretForm version={app.version} onDone={() => setChanging(false)} />
              )}
            </DialogContent>
          </Dialog>
          <ConfirmDialog
            open={asking}
            onOpenChange={(open) => {
              setAsking(open)
              if (!open) remove.reset()
            }}
            title={t('backup.drive.app.removeTitle')}
            text={t('backup.drive.app.removeText')}
            confirmLabel={t('backup.drive.app.remove')}
            destructive
            pending={remove.isPending}
            error={remove.error}
            errorView={
              <SaveError
                error={remove.error}
                onReload={() => {
                  remove.reset()
                  reload()
                }}
              />
            }
            onConfirm={() => remove.mutate(app.version, { onSuccess: () => setAsking(false) })}
          />
        </>
      ) : (
        <>
          <p className="max-w-4xl text-sm text-muted-foreground">{t('backup.drive.app.none')}</p>
          <div>
            <Button variant="outline" onClick={() => setCreating(true)}>
              {t('backup.drive.app.open')}
            </Button>
          </div>
        </>
      )}
      <Dialog open={creating} onOpenChange={setCreating}>
        <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{t('backup.drive.app.dialogTitle')}</DialogTitle>
            <DialogDescription>{t('backup.drive.app.dialogText')}</DialogDescription>
          </DialogHeader>
          {creating && <AppForm onDone={() => setCreating(false)} />}
        </DialogContent>
      </Dialog>
    </div>
  )
}
