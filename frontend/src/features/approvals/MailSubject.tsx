import { useTranslation } from 'react-i18next'
import type { Approval } from './queries'

type Mail = NonNullable<Approval['mail']>
type Person = NonNullable<Mail['to']>[number]

function people(list: Person[] | undefined): string {
  return (list ?? []).map((p) => (p.name ? `${p.name} <${p.address}>` : p.address)).join(', ')
}

/** What a waiting `send_mail` would send, for the person asked (plan M11 task 19): the
 *  draft in exactly the version the release is bound to: sender, recipients, subject
 *  and the whole text, open (she releases exactly what she sees). A stale one (the
 *  draft or the mailbox changed since, or she may no longer send from it) shows
 *  nothing of the draft and cannot be released (`useReleasable`). A reply names the
 *  ticket it answers when she reads it, else only that it is one (review R19M-10). */
export function MailSubject({ mail }: { mail: Mail }) {
  const { t } = useTranslation()
  if (mail.stale) {
    return (
      <p role="note" className="rounded-md border px-2 py-1 text-xs text-muted-foreground">
        {t('approvals.mail.stale')}
      </p>
    )
  }
  const cc = people(mail.cc)
  const sender = mail.sender ?? ''
  const from = mail.label && mail.label !== sender ? `${mail.label} <${sender}>` : sender
  return (
    <figure
      aria-label={t('approvals.mail.label')}
      className="flex flex-col gap-1 rounded-md border bg-muted/30 p-2 text-xs"
    >
      <p>{t('approvals.mail.intro')}</p>
      <dl className="grid grid-cols-[auto_1fr] gap-x-2 gap-y-0.5">
        <dt className="font-medium">{t('approvals.mail.from')}</dt>
        <dd className="break-words">{from}</dd>
        <dt className="font-medium">{t('approvals.mail.to')}</dt>
        <dd className="break-words">{people(mail.to)}</dd>
        {cc && (
          <>
            <dt className="font-medium">{t('approvals.mail.cc')}</dt>
            <dd className="break-words">{cc}</dd>
          </>
        )}
        <dt className="font-medium">{t('approvals.mail.subject')}</dt>
        <dd className="break-words">{mail.subject ?? ''}</dd>
      </dl>
      {mail.reply && (
        <p className="text-muted-foreground">
          {mail.reply_ticket
            ? t('approvals.mail.replyTicket', { key: mail.reply_ticket })
            : t('approvals.mail.reply')}
        </p>
      )}
      <pre
        aria-label={t('approvals.mail.text')}
        className="max-h-80 overflow-auto rounded-md border bg-background p-2 font-sans break-words whitespace-pre-wrap"
      >
        {mail.text ?? ''}
      </pre>
    </figure>
  )
}
