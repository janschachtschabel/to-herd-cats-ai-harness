import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { SaveError } from '@/features/shared/forms'
import { LoadingState } from '@/features/shared/states'
import { codeText } from '@/lib/errors'
import { formatDateTime } from '@/lib/format'
import { addressList, addressText } from '../format'
import { useReply } from '../mutations'
import { useMessage, type Mail } from '../queries'
import { TakeOverDialog, type TakeOverKind } from '../takeover/TakeOverDialog'
import { Attachments } from './Attachments'
import { AskFailed } from './ListState'

/** The notes a mail's reading leaves (`MailOut.problems`) that have their own words. */
const PROBLEMS = new Set([
  'mail.unreadable',
  'mail.too_costly',
  'mail.too_large',
  'mail.charset_unknown',
  'mail.header_invalid',
  'mail.header_limit',
  'mail.part_limit',
])

/** One mail as text: its text is plain text (an HTML mail as the server turned it
 *  into text; nothing of it is ever markup here), the sender always with the address.
 *  It says when the text was HTML, cut, read only in part or too large. Replying makes
 *  a draft (`mail.send`); taking over makes a ticket or a message. */
export function MessageView({
  mailboxId,
  remoteId,
  sends,
  onDraft,
  onClose,
}: {
  mailboxId: string
  remoteId: string
  sends: boolean
  onDraft: (draftId: string) => void
  onClose: () => void
}) {
  const { t } = useTranslation()
  const message = useMessage(mailboxId, remoteId)
  const reply = useReply(mailboxId)
  const [taking, setTaking] = useState<TakeOverKind | null>(null)
  if (message.isPending) return <LoadingState rows={6} />
  if (message.isError) {
    return <AskFailed error={message.error} onRetry={() => void message.refetch()} />
  }
  const mail = message.data
  const answer = (all: boolean) =>
    reply.mutate({ remoteId, all }, { onSuccess: (draft) => onDraft(draft.id) })
  return (
    <article className="flex flex-col gap-4" aria-labelledby="mail-subject">
      <header className="flex flex-col gap-1">
        <h2 id="mail-subject" className="text-lg font-semibold break-words">
          {mail.subject || t('mail.list.noSubject')}
        </h2>
        <Head mail={mail} />
      </header>
      <Notes mail={mail} />
      <div className="flex flex-wrap gap-2">
        {sends && (
          <>
            <Button size="sm" disabled={reply.isPending} onClick={() => answer(false)}>
              {t('mail.message.reply')}
            </Button>
            <Button
              size="sm"
              variant="outline"
              disabled={reply.isPending}
              onClick={() => answer(true)}
            >
              {t('mail.message.replyAll')}
            </Button>
          </>
        )}
        <Button size="sm" variant="outline" onClick={() => setTaking('ticket')}>
          {t('mail.message.toTicket')}
        </Button>
        <Button size="sm" variant="outline" onClick={() => setTaking('thread')}>
          {t('mail.message.toThread')}
        </Button>
        <Button size="sm" variant="ghost" onClick={onClose}>
          {t('mail.message.close')}
        </Button>
      </div>
      <SaveError error={reply.error} />
      {mail.text ? (
        <div className="max-w-4xl rounded-md border p-3 font-sans text-sm break-words whitespace-pre-wrap">
          {mail.text}
        </div>
      ) : (
        <p className="text-sm text-muted-foreground">{t('mail.message.noText')}</p>
      )}
      <Attachments mailboxId={mailboxId} mail={mail} />
      {taking && (
        <TakeOverDialog
          kind={taking}
          mailboxId={mailboxId}
          remoteId={remoteId}
          onClose={() => setTaking(null)}
        />
      )}
    </article>
  )
}

function Head({ mail }: { mail: Mail }) {
  const { t, i18n } = useTranslation()
  const rows: [string, string][] = [
    [t('mail.message.from'), mail.sender ? addressText(mail.sender) : t('mail.list.noSender')],
  ]
  if (mail.reply_to.length > 0) rows.push([t('mail.message.replyTo'), addressList(mail.reply_to)])
  if (mail.to.length > 0) rows.push([t('mail.message.to'), addressList(mail.to)])
  if (mail.cc.length > 0) rows.push([t('mail.message.cc'), addressList(mail.cc)])
  rows.push([
    t('mail.message.date'),
    mail.date ? formatDateTime(mail.date, i18n.language) : t('mail.message.noDate'),
  ])
  return (
    <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-0.5 text-sm">
      {rows.map(([label, value]) => (
        <div key={label} className="contents">
          <dt className="text-muted-foreground">{label}</dt>
          <dd className="break-all">{value}</dd>
        </div>
      ))}
    </dl>
  )
}

function Notes({ mail }: { mail: Mail }) {
  const { t } = useTranslation()
  const notes: string[] = []
  if (mail.from_html) notes.push(t('mail.message.fromHtml'))
  if (mail.truncated) notes.push(t('mail.message.truncated'))
  if (!mail.attachments_complete) notes.push(t('mail.message.attachmentsIncomplete'))
  for (const code of mail.problems) {
    const text = PROBLEMS.has(code)
      ? t(`mail.message.problem.${code.slice('mail.'.length)}`)
      : codeText(t, code)
    if (text && !notes.includes(text)) notes.push(text)
  }
  if (notes.length === 0) return null
  return (
    <ul className="flex flex-col gap-1 rounded-md border border-dashed p-2 text-xs text-muted-foreground">
      {notes.map((note) => (
        <li key={note}>{note}</li>
      ))}
    </ul>
  )
}
