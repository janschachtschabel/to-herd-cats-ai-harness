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
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { formatDateTime } from '@/lib/format'
import type { MailboxAbilities } from '../abilities'
import { useMailboxMutations } from '../mutations'
import type { Mailbox } from '../queries'
import { AgentSendSwitch } from './AgentSendSwitch'
import { AgentSwitch } from './AgentSwitch'
import { ConnectImap } from './ConnectImap'
import { IntakeSwitch } from './IntakeSwitch'
import { MailError } from './MailError'
import { ReconnectGmail, ReconnectImap } from './Reconnect'
import { mailboxName, stateText, whyText } from './words'

/** One mailbox: its name, address, kind, state and why; for whoever manages it
 *  checking it now, changing it (IMAP), connecting it again and letting it go; a
 *  team mailbox's intake for its moderators; her own opened to her agents. */
export function MailboxRow({
  mailbox,
  abilities,
}: {
  mailbox: Mailbox
  abilities: MailboxAbilities
}) {
  const { t, i18n } = useTranslation()
  const { check, disconnect } = useMailboxMutations()
  const [editing, setEditing] = useState(false)
  const [reconnecting, setReconnecting] = useState(false)
  const [asking, setAsking] = useState(false)
  const name = mailboxName(t, mailbox)
  const why = whyText(t, mailbox)
  const resting = mailbox.state !== 'active'
  return (
    <li aria-label={name} className="flex flex-col gap-2 p-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="font-medium break-words">{name}</p>
          {mailbox.address && mailbox.label && (
            <p className="text-xs break-all text-muted-foreground">{mailbox.address}</p>
          )}
          <p className="text-xs text-muted-foreground">
            {t(`mail.mailboxes.kind.${mailbox.kind}`)} · {stateText(t, mailbox)}
          </p>
          {why && <p className="text-xs text-muted-foreground">{why}</p>}
          {mailbox.intake && mailbox.last_polled_at && (
            <p className="text-xs text-muted-foreground">
              {t('mail.mailboxes.polled', {
                date: formatDateTime(mailbox.last_polled_at, i18n.language),
              })}
            </p>
          )}
        </div>
        <div className="flex flex-wrap gap-2">
          {abilities.manage && (
            <Button
              size="sm"
              variant="outline"
              disabled={check.isPending}
              onClick={() => check.mutate(mailbox)}
            >
              {t('mail.mailboxes.check')}
            </Button>
          )}
          {abilities.manage && mailbox.kind === 'imap' && (
            <Button size="sm" variant="outline" onClick={() => setEditing(true)}>
              {t('mail.mailboxes.edit')}
            </Button>
          )}
          {abilities.manage && resting && mailbox.kind === 'imap' && (
            <Button size="sm" variant="outline" onClick={() => setReconnecting((on) => !on)}>
              {t('mail.mailboxes.reconnect')}
            </Button>
          )}
          {abilities.disconnect && (
            <Button size="sm" variant="outline" onClick={() => setAsking(true)}>
              {t('mail.mailboxes.disconnect')}
            </Button>
          )}
        </div>
      </div>
      {check.isSuccess && (
        <p role="status" className="text-sm">
          {t('mail.mailboxes.checked')}
        </p>
      )}
      <MailError error={check.error} />
      {abilities.manage && resting && mailbox.kind === 'gmail' && (
        <ReconnectGmail mailbox={mailbox} />
      )}
      {reconnecting && <ReconnectImap mailbox={mailbox} onDone={() => setReconnecting(false)} />}
      <IntakeSwitch mailbox={mailbox} moderates={abilities.intake} />
      <AgentSwitch mailbox={mailbox} manages={abilities.manage} />
      <AgentSendSwitch mailbox={mailbox} manages={abilities.manage} />
      <Dialog open={editing} onOpenChange={setEditing}>
        <DialogContent className="max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>{t('mail.imap.editTitle')}</DialogTitle>
            <DialogDescription>{name}</DialogDescription>
          </DialogHeader>
          <ConnectImap
            mailbox={mailbox}
            onDone={() => setEditing(false)}
            onCancel={() => setEditing(false)}
          />
        </DialogContent>
      </Dialog>
      <ConfirmDialog
        open={asking}
        onOpenChange={(open) => {
          setAsking(open)
          if (!open) disconnect.reset()
        }}
        title={t('mail.mailboxes.disconnectTitle', { name })}
        text={t('mail.mailboxes.disconnectText')}
        confirmLabel={t('mail.mailboxes.disconnect')}
        destructive
        pending={disconnect.isPending}
        error={disconnect.error}
        onConfirm={() => disconnect.mutate(mailbox, { onSuccess: () => setAsking(false) })}
      />
    </li>
  )
}
