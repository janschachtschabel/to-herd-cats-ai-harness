import { Link, useNavigate } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { SaveError } from '@/features/shared/forms'
import { ErrorState, LoadMore } from '@/features/shared/states'
import { formatDateTime } from '@/lib/format'
import { useReply } from '../mutations'
import { useMailRefs, type MailRef } from '../queries'

/** „Aus E-Mail“ under a ticket: the mails it was made of (plan M11 task 14). Nothing of
 *  the mail is stored here; the original opens in its mailbox, and only where she may
 *  open that mailbox now (`can_open`, judged by the server). Hidden while empty. */
export function MailRefs({ ticketNumber }: { ticketNumber: number }) {
  const { t } = useTranslation()
  const refs = useMailRefs(ticketNumber)
  if (refs.isPending) return null
  if (refs.isError) {
    // A ticket she reads always answers; anything else is a passing failure.
    return <ErrorState error={refs.error} onRetry={() => void refs.refetch()} />
  }
  if (refs.items.length === 0) return null
  return (
    <section aria-labelledby="mail-refs-title" className="flex flex-col gap-2">
      <h2 id="mail-refs-title" className="text-sm font-semibold">
        {t('mail.refs.title')}
      </h2>
      <ul className="flex flex-col gap-2">
        {refs.items.map((ref) => (
          <MailRefRow key={ref.id} mailRef={ref} />
        ))}
      </ul>
      <LoadMore
        hasMore={refs.hasMore}
        loading={refs.loadingMore}
        error={refs.moreError}
        onLoad={refs.loadMore}
      />
    </section>
  )
}

function MailRefRow({ mailRef }: { mailRef: MailRef }) {
  const { t, i18n } = useTranslation()
  const date = formatDateTime(mailRef.created_at, i18n.language)
  const opens = mailRef.can_open && mailRef.mailbox_id !== null && mailRef.remote_id !== null
  return (
    <li className="rounded-md border p-3 text-sm">
      <p>{t(`mail.refs.${mailRef.kind}`, { date })}</p>
      {opens ? (
        <Opens mailboxId={mailRef.mailbox_id!} remoteId={mailRef.remote_id!} refId={mailRef.id} />
      ) : (
        <p className="mt-1 text-muted-foreground">{t('mail.refs.closed')}</p>
      )}
    </li>
  )
}

function Opens({
  mailboxId,
  remoteId,
  refId,
}: {
  mailboxId: string
  remoteId: string
  refId: string
}) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const reply = useReply(mailboxId)
  const answer = () =>
    reply.mutate(
      { remoteId, all: false, mailRefId: refId },
      {
        onSuccess: (draft) =>
          void navigate({
            to: '/mail',
            search: { mailbox: mailboxId, view: 'drafts', draft: draft.id },
          }),
      },
    )
  return (
    <div className="mt-2 flex flex-col gap-1">
      <div className="flex flex-wrap gap-2">
        <Button asChild size="sm" variant="outline">
          <Link to="/mail" search={{ mailbox: mailboxId, mail: remoteId }}>
            {t('mail.refs.open')}
          </Link>
        </Button>
        <Button size="sm" variant="outline" disabled={reply.isPending} onClick={answer}>
          {t('mail.refs.reply')}
        </Button>
      </div>
      <SaveError error={reply.error} />
    </div>
  )
}
