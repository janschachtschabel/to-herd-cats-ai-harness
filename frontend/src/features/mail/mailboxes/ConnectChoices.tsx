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
import { ConnectGmail } from './ConnectGmail'
import { ConnectImap } from './ConnectImap'

/** The two ways to connect a mailbox: IMAP in a dialog, or Gmail through Google's
 *  consent. `spaceId`: a team mailbox, else her own. */
export function ConnectChoices({ spaceId = null }: { spaceId?: string | null }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  return (
    <div className="flex flex-col gap-3">
      <div>
        <Button size="sm" variant="outline" onClick={() => setOpen(true)}>
          {t('mail.mailboxes.connectImap')}
        </Button>
      </div>
      <ConnectGmail spaceId={spaceId} />
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>{t('mail.imap.title')}</DialogTitle>
            <DialogDescription>{t('mail.mailboxes.hint')}</DialogDescription>
          </DialogHeader>
          <ConnectImap
            spaceId={spaceId}
            onDone={() => setOpen(false)}
            onCancel={() => setOpen(false)}
          />
        </DialogContent>
      </Dialog>
    </div>
  )
}
