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
import { addressText } from '../format'
import type { Draft } from '../queries'

/** Asks before a mail goes out, naming exactly the recipients the saved draft holds
 *  (not what the form shows) and the sender. `again`: its first send may have gone
 *  out, so it may arrive twice. */
export function SendDialog({
  draft,
  from,
  again,
  pending,
  error,
  onSend,
  onClose,
}: {
  draft: Draft
  from: string
  again: boolean
  pending: boolean
  error: unknown
  onSend: () => void
  onClose: () => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>
            {again ? t('mail.draft.resendTitle') : t('mail.draft.confirmTitle')}
          </DialogTitle>
          <DialogDescription>
            {again ? t('mail.draft.resendText') : t('mail.draft.confirmText', { from })}
          </DialogDescription>
        </DialogHeader>
        <ul aria-label={t('mail.draft.to')} className="flex flex-col gap-0.5 text-sm break-all">
          {draft.to.map((person) => (
            <li key={person.address}>{addressText(person)}</li>
          ))}
        </ul>
        {draft.cc.length > 0 && (
          <>
            <p className="text-sm text-muted-foreground">{t('mail.draft.confirmCc')}</p>
            <ul aria-label={t('mail.draft.cc')} className="flex flex-col gap-0.5 text-sm break-all">
              {draft.cc.map((person) => (
                <li key={person.address}>{addressText(person)}</li>
              ))}
            </ul>
          </>
        )}
        <SaveError error={error} />
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            {t('actions.cancel')}
          </Button>
          <Button variant={again ? 'destructive' : 'default'} disabled={pending} onClick={onSend}>
            {t('mail.draft.confirmSend')}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
