import { TriangleAlert } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { SaveError } from '@/features/shared/forms'
import { useMailboxMutations } from '../mutations'
import type { Mailbox } from '../queries'

/** Whether agents that work on their own send from this mailbox without asking (Jan,
 *  30 Dec 2026: only where its people allowed it, and never without a warning). One's
 *  own mailbox only once it is open to one's agents; a team mailbox for who moderates
 *  it. Switching on asks first and says that nobody reads the mail before it goes. */
export function AgentSendSwitch({ mailbox, manages }: { mailbox: Mailbox; manages: boolean }) {
  const { t } = useTranslation()
  const { change } = useMailboxMutations()
  const [asking, setAsking] = useState(false)
  const own = mailbox.ownership === 'person'
  if (!manages || (own && !mailbox.ai_access)) return null
  const set = (agents_send: boolean) =>
    change.mutate({ mailbox, body: { agents_send } }, { onSuccess: () => setAsking(false) })
  const warning = `${t('mail.agentsSend.warning')} ${t(
    own ? 'mail.agentsSend.whoOwn' : 'mail.agentsSend.whoTeam',
  )}`
  return (
    <div className="flex flex-col gap-2 rounded-md border p-3">
      <p className="text-sm font-medium">{t('mail.agentsSend.title')}</p>
      <p className="flex items-start gap-1.5 text-sm">
        {mailbox.agents_send && (
          <TriangleAlert
            className="mt-0.5 size-4 shrink-0 text-amber-700 dark:text-amber-300"
            aria-hidden
          />
        )}
        {mailbox.agents_send ? t('mail.agentsSend.on') : t('mail.agentsSend.off')}
      </p>
      <p className="text-xs text-muted-foreground">{warning}</p>
      {!asking && <SaveError error={change.error} />}
      <div>
        {mailbox.agents_send ? (
          <Button
            size="sm"
            variant="outline"
            disabled={change.isPending}
            onClick={() => set(false)}
          >
            {t('mail.agentsSend.disable')}
          </Button>
        ) : (
          <Button size="sm" variant="outline" onClick={() => setAsking(true)}>
            {t('mail.agentsSend.enable')}
          </Button>
        )}
      </div>
      <ConfirmDialog
        open={asking}
        onOpenChange={(open) => {
          setAsking(open)
          if (!open) change.reset()
        }}
        title={t('mail.agentsSend.confirmTitle')}
        text={warning}
        confirmLabel={t('mail.agentsSend.confirm')}
        destructive
        pending={change.isPending}
        error={change.error}
        onConfirm={() => set(true)}
      />
    </div>
  )
}
