import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { CalDavConnect } from './CalDavConnect'
import { GoogleConnect } from './GoogleConnect'
import { PrivacyNote } from './PrivacyNote'

type Provider = 'google' | 'caldav'

/** „Kalenderkonto verbinden“: Google (through one of the organisation's calendar apps)
 *  or a CalDAV server, after saying what linking means for who may see it (J1). */
export function ConnectDialog({
  open,
  onOpenChange,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const id = useId()
  const [provider, setProvider] = useState<Provider | null>(null)
  const close = (next: boolean) => {
    onOpenChange(next)
    if (!next) setProvider(null)
  }
  return (
    <Dialog open={open} onOpenChange={close}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{t('calendar.accounts.connectTitle')}</DialogTitle>
          <DialogDescription>{t('calendar.accounts.connectDescription')}</DialogDescription>
        </DialogHeader>
        <PrivacyNote />
        <fieldset className="flex flex-col gap-2">
          <legend className="mb-1 text-sm font-medium">{t('calendar.accounts.provider')}</legend>
          {(['google', 'caldav'] as const).map((choice) => (
            <label key={choice} className="flex items-start gap-2 text-sm">
              <input
                type="radio"
                name={`${id}-provider`}
                className="mt-0.5 size-4 accent-primary"
                checked={provider === choice}
                onChange={() => setProvider(choice)}
              />
              <span>
                <span className="font-medium">{t(`calendar.accounts.providers.${choice}`)}</span>
                <span className="block text-xs text-muted-foreground">
                  {t(`calendar.accounts.providers.${choice}Hint`)}
                </span>
              </span>
            </label>
          ))}
        </fieldset>
        {provider === 'google' && <GoogleConnect />}
        {provider === 'caldav' && <CalDavConnect onDone={() => close(false)} />}
      </DialogContent>
    </Dialog>
  )
}
