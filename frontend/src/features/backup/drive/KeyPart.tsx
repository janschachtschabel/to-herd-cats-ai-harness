import { KeyRound } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { SaveError } from '@/features/shared/forms'
import { CopyButton } from '@/features/tokens/CopyButton'
import { formatDateTime } from '@/lib/format'
import { useKeySaved, useReloadDrive, useRenewKey, useShowKey, type Copying } from './queries'

/** The recovery key: without it nobody opens a copy once this installation is gone, so
 *  the page insists until an owner says it is kept elsewhere. One this installation can
 *  no longer read is replaced, never silently. */
export function KeyPart({ copying }: { copying: Copying }) {
  const { t, i18n } = useTranslation()
  const [open, setOpen] = useState(false)
  if (!copying.key_readable) return <UnreadableKey version={copying.version} />
  return (
    <>
      <Alert>
        <KeyRound aria-hidden />
        <AlertDescription className="flex flex-col items-start gap-2 text-foreground">
          <p>
            {copying.key_saved_at
              ? t('backup.drive.key.saved', {
                  at: formatDateTime(copying.key_saved_at, i18n.language),
                })
              : t('backup.drive.key.notSaved')}
          </p>
          <Button
            size="sm"
            variant={copying.key_saved_at ? 'outline' : 'default'}
            onClick={() => setOpen(true)}
          >
            {t('backup.drive.key.show')}
          </Button>
        </AlertDescription>
      </Alert>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>{t('backup.drive.key.title')}</DialogTitle>
            <DialogDescription>{t('backup.drive.key.text')}</DialogDescription>
          </DialogHeader>
          {open && <KeyView onDone={() => setOpen(false)} />}
        </DialogContent>
      </Dialog>
    </>
  )
}

/** The key only on a press, and only in this dialog's memory. */
function KeyView({ onDone }: { onDone: () => void }) {
  const { t } = useTranslation()
  const show = useShowKey()
  const saved = useKeySaved()
  return (
    <>
      {show.data ? (
        <div className="flex min-w-0 flex-col gap-2">
          <code
            aria-label={t('backup.drive.key.label')}
            className="rounded bg-muted p-3 font-mono text-sm break-all"
          >
            {show.data}
          </code>
          <div>
            <CopyButton text={show.data} label={t('backup.drive.key.copy')} />
          </div>
        </div>
      ) : (
        <div>
          <Button variant="outline" disabled={show.isPending} onClick={() => show.mutate()}>
            {t('backup.drive.key.reveal')}
          </Button>
        </div>
      )}
      <SaveError error={show.error ?? saved.error} />
      <DialogFooter>
        <Button variant="outline" onClick={onDone}>
          {t('actions.close')}
        </Button>
        {show.data && (
          <Button
            disabled={saved.isPending}
            onClick={() => saved.mutate(undefined, { onSuccess: onDone })}
          >
            {t('backup.drive.key.confirm')}
          </Button>
        )}
      </DialogFooter>
    </>
  )
}

function UnreadableKey({ version }: { version: number }) {
  const { t } = useTranslation()
  const renew = useRenewKey()
  const reload = useReloadDrive()
  const [asking, setAsking] = useState(false)
  return (
    <Alert variant="destructive">
      <AlertDescription className="flex flex-col items-start gap-2">
        <p>{t('backup.drive.key.unreadable')}</p>
        <Button size="sm" variant="outline" onClick={() => setAsking(true)}>
          {t('backup.drive.key.renewOpen')}
        </Button>
        <ConfirmDialog
          open={asking}
          onOpenChange={(open) => {
            setAsking(open)
            if (!open) renew.reset()
          }}
          title={t('backup.drive.key.renewTitle')}
          text={t('backup.drive.key.renewText')}
          confirmLabel={t('backup.drive.key.renew')}
          destructive
          pending={renew.isPending}
          error={renew.error}
          errorView={
            <SaveError
              error={renew.error}
              onReload={() => {
                renew.reset()
                reload()
              }}
            />
          }
          onConfirm={() => renew.mutate(version, { onSuccess: () => setAsking(false) })}
        />
      </AlertDescription>
    </Alert>
  )
}
