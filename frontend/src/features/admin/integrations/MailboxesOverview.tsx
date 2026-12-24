import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { stateText, whyText } from '@/features/mail/mailboxes/words'
import { useSpaces } from '@/features/spaces/queries'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { ErrorState, LoadingState, LoadMore } from '@/features/shared/states'
import { useAdminMail, useAdminMailMutations, type AdminMailbox } from './mailQueries'

/** Every mailbox of the organisation, without content (decision 3): whose it is (a
 *  person, or a space by name where the space is listed for her), its kind, the IMAP
 *  server, a team mailbox's address (never a person's) and its state; „Trennen“
 *  deletes the access without reading anything (audited). */
export function MailboxesOverview() {
  const { t } = useTranslation()
  const id = useId()
  const { mailboxes } = useAdminMail()
  const spaces = new Map(useSpaces().items.map((space) => [space.id, space.name]))
  return (
    <section
      aria-labelledby={`${id}-title`}
      className="flex max-w-2xl flex-col gap-3 rounded-lg border p-4"
    >
      <div>
        <h2 id={`${id}-title`} className="text-base font-semibold">
          {t('mail.admin.overview.title')}
        </h2>
        <p className="text-sm text-muted-foreground">{t('mail.admin.overview.hint')}</p>
      </div>
      {mailboxes.isPending ? (
        <LoadingState rows={2} />
      ) : mailboxes.isError ? (
        <ErrorState error={mailboxes.error} onRetry={() => void mailboxes.refetch()} />
      ) : mailboxes.items.length === 0 ? (
        <p className="text-sm text-muted-foreground">{t('mail.admin.overview.empty')}</p>
      ) : (
        <ul className="flex flex-col divide-y rounded-md border">
          {mailboxes.items.map((mailbox) => (
            <MailboxItem
              key={mailbox.id}
              mailbox={mailbox}
              owner={
                mailbox.space_id
                  ? t('mail.admin.overview.spaceOf', {
                      name: spaces.get(mailbox.space_id) ?? t('mail.admin.overview.aSpace'),
                    })
                  : t('mail.admin.overview.person')
              }
            />
          ))}
        </ul>
      )}
      <LoadMore
        hasMore={mailboxes.hasMore}
        loading={mailboxes.loadingMore}
        error={mailboxes.moreError}
        onLoad={mailboxes.loadMore}
      />
    </section>
  )
}

function MailboxItem({ mailbox, owner }: { mailbox: AdminMailbox; owner: string }) {
  const { t } = useTranslation()
  const { disconnect } = useAdminMailMutations()
  const [asking, setAsking] = useState(false)
  const kind =
    mailbox.kind === 'gmail' ? t('mail.admin.overview.gmail') : t('mail.admin.overview.imap')
  const name = mailbox.address ?? (mailbox.host ? `${kind} · ${mailbox.host}` : kind)
  const why = whyText(t, mailbox)
  return (
    <li
      aria-label={`${owner}: ${name}`}
      className="flex flex-wrap items-start justify-between gap-2 p-3"
    >
      <div className="min-w-0 text-sm">
        <p className="font-medium break-words">{name}</p>
        <p className="text-xs text-muted-foreground">
          {owner} · {kind} · {stateText(t, mailbox)}
        </p>
        {why && <p className="text-xs text-muted-foreground">{why}</p>}
      </div>
      <Button size="sm" variant="outline" onClick={() => setAsking(true)}>
        {t('mail.admin.overview.disconnect')}
      </Button>
      <ConfirmDialog
        open={asking}
        onOpenChange={(open) => {
          setAsking(open)
          if (!open) disconnect.reset()
        }}
        title={t('mail.admin.overview.disconnectTitle')}
        text={t('mail.admin.overview.disconnectText')}
        confirmLabel={t('mail.admin.overview.disconnect')}
        destructive
        pending={disconnect.isPending}
        error={disconnect.error}
        onConfirm={() => disconnect.mutate(mailbox, { onSuccess: () => setAsking(false) })}
      />
    </li>
  )
}
