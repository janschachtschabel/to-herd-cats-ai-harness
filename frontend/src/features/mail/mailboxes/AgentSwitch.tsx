import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { SaveError } from '@/features/shared/forms'
import { useMailboxMutations } from '../mutations'
import type { Mailbox } from '../queries'

/** Her own mailbox opened to her agents (plan M11 task 18, decision 19): switched on,
 *  an agent reads and searches it only alone with her or in her own automation, and
 *  what it read stays hers until she releases it. Never offered for a team mailbox
 *  (the server refuses it too); switching on asks first and says all that in words. */
export function AgentSwitch({ mailbox, manages }: { mailbox: Mailbox; manages: boolean }) {
  const { t } = useTranslation()
  const { change } = useMailboxMutations()
  const [asking, setAsking] = useState(false)
  if (mailbox.ownership !== 'person' || !manages) return null
  const set = (ai_access: boolean) =>
    change.mutate({ mailbox, body: { ai_access } }, { onSuccess: () => setAsking(false) })
  return (
    <div className="flex flex-col gap-2 rounded-md border p-3">
      <p className="text-sm font-medium">{t('mail.agents.title')}</p>
      <p className="text-sm">{mailbox.ai_access ? t('mail.agents.on') : t('mail.agents.off')}</p>
      <p className="text-xs text-muted-foreground">{t('mail.agents.warning')}</p>
      {!asking && <SaveError error={change.error} />}
      <div>
        {mailbox.ai_access ? (
          <Button
            size="sm"
            variant="outline"
            disabled={change.isPending}
            onClick={() => set(false)}
          >
            {t('mail.agents.disable')}
          </Button>
        ) : (
          <Button size="sm" variant="outline" onClick={() => setAsking(true)}>
            {t('mail.agents.enable')}
          </Button>
        )}
      </div>
      <ConfirmDialog
        open={asking}
        onOpenChange={(open) => {
          setAsking(open)
          if (!open) change.reset()
        }}
        title={t('mail.agents.confirmTitle')}
        text={t('mail.agents.warning')}
        confirmLabel={t('mail.agents.confirm')}
        pending={change.isPending}
        error={change.error}
        onConfirm={() => set(true)}
      />
    </div>
  )
}
