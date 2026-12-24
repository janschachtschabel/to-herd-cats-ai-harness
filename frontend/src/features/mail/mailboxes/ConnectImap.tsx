import { useQueryClient } from '@tanstack/react-query'
import { ChangedMeanwhile } from '@/features/shared/ChangedMeanwhile'
import { useOpenedRow } from '@/features/shared/opened'
import { useConnectImap, useMailboxMutations } from '../mutations'
import { mailboxesQuery, type Mailbox } from '../queries'
import {
  changeBody,
  createBody,
  emptyValues,
  routeChanged,
  valuesOf,
  type ImapValues,
} from './imap'
import { ImapForm } from './ImapForm'
import { MailError } from './MailError'

const FIELD_LABELS = {
  label: 'mail.imap.label',
  username: 'mail.imap.username',
  imap_host: 'mail.imap.imapHost',
  imap_port: 'mail.imap.imapPort',
  imap_security: 'mail.imap.security',
  smtp_host: 'mail.imap.smtpHost',
  smtp_port: 'mail.imap.smtpPort',
  smtp_security: 'mail.imap.security',
  file_sent: 'mail.imap.fileSent',
}

/** Connecting an IMAP mailbox (her own, or a space's with `spaceId`), or changing one
 *  (`mailbox`). The password field always starts empty: a stored one never comes
 *  back; changing the route (server, port, security, user name) asks for it again. */
export function ConnectImap({
  spaceId = null,
  mailbox,
  onDone,
  onCancel,
}: {
  spaceId?: string | null
  mailbox?: Mailbox
  onDone: () => void
  onCancel: () => void
}) {
  if (mailbox) return <ChangeMailbox mailbox={mailbox} onDone={onDone} onCancel={onCancel} />
  return <NewMailbox spaceId={spaceId} onDone={onDone} onCancel={onCancel} />
}

interface Ways {
  onDone: () => void
  onCancel: () => void
}

function NewMailbox({ spaceId, onDone, onCancel }: Ways & { spaceId: string | null }) {
  const connect = useConnectImap(spaceId)
  return (
    <ImapForm
      creating
      start={emptyValues()}
      pending={connect.isPending}
      onSave={(values) => connect.mutate(createBody(values), { onSuccess: onDone })}
      onCancel={onCancel}
    >
      <MailError error={connect.error} />
    </ImapForm>
  )
}

/** Changing goes at the version the form was opened with until a 409 is answered by
 *  loading the current row; only what differs from the opened one is sent. */
function ChangeMailbox({ mailbox, onDone, onCancel }: Ways & { mailbox: Mailbox }) {
  const queryClient = useQueryClient()
  const { change } = useMailboxMutations()
  const row = useOpenedRow(mailbox, (r) => createBody(valuesOf(r)))
  const { opened } = row
  const reload = () =>
    row.reload(async () => {
      const fresh = await queryClient.fetchQuery({ ...mailboxesQuery, staleTime: 0 })
      return fresh.find((one) => one.id === mailbox.id)
    }, change.reset)
  const save = (values: ImapValues) => {
    const body = changeBody(opened, values)
    if (Object.keys(body).length === 0) return onDone()
    change.mutate({ mailbox: { ...opened, version: row.version }, body }, { onSuccess: onDone })
  }
  return (
    <ImapForm
      start={valuesOf(mailbox)}
      needsPassword={(values) => routeChanged(changeBody(opened, values))}
      pending={change.isPending}
      onSave={save}
      onCancel={onCancel}
    >
      <ChangedMeanwhile fields={row.meanwhile} labels={FIELD_LABELS} />
      <MailError error={change.error} onReload={() => void reload()} />
    </ImapForm>
  )
}
