import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { SaveError } from '@/features/shared/forms'
import { useAccountMutations } from './mutations'
import { useLinkMutations } from './queries'

export type ReleaseTarget =
  { kind: 'account'; id: string } | { kind: 'link'; id: string; name: string }

/** Letting go of a link or a whole account, with the choice what becomes of the
 *  mirrored events: kept (the calendar stays as an ordinary calendar of my personal
 *  space; for „only availability“ blocks without titles) or removed (the calendar is
 *  archived with them). Kept is the default. */
export function ReleaseDialog({
  target,
  open,
  onOpenChange,
}: {
  target: ReleaseTarget
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const id = useId()
  const [keep, setKeep] = useState(true)
  const { disconnect } = useAccountMutations()
  const { unlink } = useLinkMutations()
  const mutation = target.kind === 'account' ? disconnect : unlink
  const account = target.kind === 'account'
  const close = (next: boolean) => {
    onOpenChange(next)
    if (!next) {
      setKeep(true)
      mutation.reset()
    }
  }
  const confirm = () => {
    const done = { onSuccess: () => close(false) }
    if (target.kind === 'account') disconnect.mutate({ id: target.id, keepEvents: keep }, done)
    else unlink.mutate({ linkId: target.id, keepEvents: keep }, done)
  }
  return (
    <Dialog open={open} onOpenChange={close}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>
            {account
              ? t('calendar.accounts.release.accountTitle')
              : t('calendar.accounts.release.linkTitle', { name: target.name })}
          </DialogTitle>
          <DialogDescription>
            {account
              ? t('calendar.accounts.release.accountText')
              : t('calendar.accounts.release.linkText')}
          </DialogDescription>
        </DialogHeader>
        <fieldset className="flex flex-col gap-2">
          <legend className="mb-1 text-sm font-medium">
            {t('calendar.accounts.release.what')}
          </legend>
          <label className="flex items-start gap-2 text-sm">
            <input
              type="radio"
              name={`${id}-keep`}
              className="mt-0.5 size-4 accent-primary"
              checked={keep}
              onChange={() => setKeep(true)}
            />
            <span>{t('calendar.accounts.release.keep')}</span>
          </label>
          <label className="flex items-start gap-2 text-sm">
            <input
              type="radio"
              name={`${id}-keep`}
              className="mt-0.5 size-4 accent-primary"
              checked={!keep}
              onChange={() => setKeep(false)}
            />
            <span>{t('calendar.accounts.release.remove')}</span>
          </label>
        </fieldset>
        <SaveError error={mutation.error} />
        <DialogFooter>
          <Button variant="outline" onClick={() => close(false)}>
            {t('actions.cancel')}
          </Button>
          <Button variant="destructive" disabled={mutation.isPending} onClick={confirm}>
            {account
              ? t('calendar.accounts.release.disconnect')
              : t('calendar.accounts.release.unlink')}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
