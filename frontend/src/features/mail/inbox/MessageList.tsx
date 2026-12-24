import { Paperclip } from 'lucide-react'
import { useRef, type KeyboardEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { EmptyState, LoadMore, LoadingState } from '@/features/shared/states'
import { formatDateTime } from '@/lib/format'
import { cn } from '@/lib/utils'
import { useInbox, useMailSearch, type ListedMail } from '../queries'
import { AskFailed } from './ListState'

/** A mailbox's inbox (or what a search found), newest first, asked from its server
 *  when opened; „Weitere laden“ asks for more. Arrow keys, Home and End move between
 *  the mails; Enter opens one. */
export function MessageList({
  mailboxId,
  q,
  selected,
  onOpen,
}: {
  mailboxId: string
  q: string
  selected: string | null
  onOpen: (remoteId: string) => void
}) {
  const { t } = useTranslation()
  const inbox = useInbox(mailboxId, { enabled: !q })
  const found = useMailSearch(mailboxId, q)
  const list = q ? found : inbox
  const ref = useRef<HTMLUListElement>(null)

  const move = (event: KeyboardEvent<HTMLUListElement>) => {
    const buttons = [
      ...(ref.current?.querySelectorAll<HTMLButtonElement>('button[data-mail]') ?? []),
    ]
    const at = buttons.indexOf(document.activeElement as HTMLButtonElement)
    const to =
      event.key === 'ArrowDown'
        ? Math.min(at + 1, buttons.length - 1)
        : event.key === 'ArrowUp'
          ? Math.max(at - 1, 0)
          : event.key === 'Home'
            ? 0
            : event.key === 'End'
              ? buttons.length - 1
              : null
    if (to === null || buttons.length === 0) return
    event.preventDefault()
    buttons[to]?.focus()
  }

  if (list.isPending) return <LoadingState rows={5} />
  if (list.isError) {
    return <AskFailed error={list.error} onRetry={() => void list.refetch()} />
  }
  if (list.items.length === 0) {
    return <EmptyState text={q ? t('mail.list.emptySearch') : t('mail.list.empty')} />
  }
  return (
    <div>
      <ul
        ref={ref}
        aria-label={q ? t('mail.search.results', { q }) : t('mail.list.label')}
        className="flex flex-col divide-y rounded-md border"
        onKeyDown={move}
      >
        {list.items.map((mail) => (
          <li key={mail.remote_id}>
            <MailRow mail={mail} current={mail.remote_id === selected} onOpen={onOpen} />
          </li>
        ))}
      </ul>
      {list.moreError && !list.loadingMore ? (
        <div className="mt-2">
          <AskFailed error={list.moreError} onRetry={list.loadMore} />
        </div>
      ) : (
        <LoadMore
          hasMore={list.hasMore}
          loading={list.loadingMore}
          error={list.moreError}
          onLoad={list.loadMore}
        />
      )}
    </div>
  )
}

function MailRow({
  mail,
  current,
  onOpen,
}: {
  mail: ListedMail
  current: boolean
  onOpen: (remoteId: string) => void
}) {
  const { t, i18n } = useTranslation()
  const sender = mail.sender
  const when = mail.date ?? mail.received_at
  return (
    <button
      type="button"
      data-mail
      aria-current={current ? 'true' : undefined}
      onClick={() => onOpen(mail.remote_id)}
      className={cn(
        'flex w-full flex-col gap-0.5 px-3 py-2 text-left hover:bg-accent focus-visible:bg-accent focus-visible:outline-none',
        current && 'bg-accent',
      )}
    >
      <span className="flex items-baseline justify-between gap-2">
        <span className={cn('flex min-w-0 gap-1 text-sm', !mail.seen && 'font-semibold')}>
          {sender ? (
            <>
              {/* Always with the address (decision 12, review M11 R16-3); the name may
                  be cut, the address is kept whole as far as the row allows. */}
              {sender.name?.trim() && sender.name.trim() !== sender.address && (
                <span className="truncate">{sender.name.trim()}</span>
              )}
              <span className="max-w-full shrink-0 truncate text-muted-foreground">
                {`<${sender.address}>`}
              </span>
            </>
          ) : (
            t('mail.list.noSender')
          )}
        </span>
        {when && (
          <span className="shrink-0 text-xs text-muted-foreground">
            {formatDateTime(when, i18n.language)}
          </span>
        )}
      </span>
      <span className="flex items-center gap-1 text-sm">
        <span className="truncate">{mail.subject || t('mail.list.noSubject')}</span>
        {mail.has_attachments && (
          <Paperclip className="size-3.5 shrink-0" aria-label={t('mail.list.attachments')} />
        )}
        {!mail.seen && <span className="sr-only">{t('mail.list.unread')}</span>}
      </span>
    </button>
  )
}
