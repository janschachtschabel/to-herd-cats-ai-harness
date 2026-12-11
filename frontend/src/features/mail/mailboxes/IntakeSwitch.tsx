import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { SaveError } from '@/features/shared/forms'
import { formatDateTime } from '@/lib/format'
import { useMailboxMutations } from '../mutations'
import type { Mailbox } from '../queries'

/** The intake of a team mailbox (plan M11 task 15b): switched on, every new mail
 *  becomes a ticket of the space, readable by everyone who reads its tickets; nothing
 *  that arrived before is taken. Shown to whoever moderates the space (`moderates`,
 *  `mail.moderate`); switching on asks first and says all that in words. */
export function IntakeSwitch({ mailbox, moderates }: { mailbox: Mailbox; moderates: boolean }) {
  const { t, i18n } = useTranslation()
  const { change } = useMailboxMutations()
  const [asking, setAsking] = useState(false)
  if (mailbox.ownership !== 'space' || !moderates) return null
  const set = (intake: boolean) =>
    change.mutate({ mailbox, body: { intake } }, { onSuccess: () => setAsking(false) })
  return (
    <div className="flex flex-col gap-2 rounded-md border p-3">
      <p className="text-sm font-medium">{t('mail.intake.title')}</p>
      <p className="text-sm">{mailbox.intake ? t('mail.intake.on') : t('mail.intake.off')}</p>
      {mailbox.intake && mailbox.intake_since && (
        <p className="text-xs text-muted-foreground">
          {t('mail.intake.since', { date: formatDateTime(mailbox.intake_since, i18n.language) })}
        </p>
      )}
      <p className="text-xs text-muted-foreground">{t('mail.intake.warning')}</p>
      {!asking && <SaveError error={change.error} />}
      <div>
        {mailbox.intake ? (
          <Button
            size="sm"
            variant="outline"
            disabled={change.isPending}
            onClick={() => set(false)}
          >
            {t('mail.intake.disable')}
          </Button>
        ) : (
          <Button size="sm" variant="outline" onClick={() => setAsking(true)}>
            {t('mail.intake.enable')}
          </Button>
        )}
      </div>
      <ConfirmDialog
        open={asking}
        onOpenChange={(open) => {
          setAsking(open)
          if (!open) change.reset()
        }}
        title={t('mail.intake.confirmTitle')}
        text={t('mail.intake.warning')}
        confirmLabel={t('mail.intake.confirm')}
        pending={change.isPending}
        error={change.error}
        onConfirm={() => set(true)}
      />
    </div>
  )
}
