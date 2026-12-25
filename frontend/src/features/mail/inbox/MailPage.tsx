import { useQuery } from '@tanstack/react-query'
import { Link } from '@tanstack/react-router'
import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { hasPermission, useMe } from '@/features/auth/queries'
import { SaveError } from '@/features/shared/forms'
import { SwitchedOff } from '@/features/shared/help/SwitchedOff'
import { EmptyState, ErrorState, LoadingState, PageHeader } from '@/features/shared/states'
import { spaceQuery } from '@/features/spaces/queries'
import { mailboxAbilities } from '../abilities'
import { DraftEditor } from '../drafts/DraftEditor'
import { DraftList } from '../drafts/DraftList'
import { stateText, mailboxName, usable } from '../mailboxes/words'
import { useDraftMutations } from '../mutations'
import { useMailboxes } from '../queries'
import { MessageList } from './MessageList'
import { MessageView } from './MessageView'

export interface MailSearch {
  mailbox?: string | undefined
  mail?: string | undefined
  draft?: string | undefined
  q?: string | undefined
  view?: 'inbox' | 'drafts' | undefined
}

/** `/mail`: the inbox of one mailbox she reads (her own while she holds `mail.connect`,
 *  a team mailbox where she reads mail), a mail, its search, and the drafts. Every
 *  inbox, search and mail asks the server only when opened (nothing of it is stored);
 *  the address holds the mailbox, the mail or draft opened and the search text. */
export function MailPage({
  search,
  onNavigate,
}: {
  search: MailSearch
  onNavigate: (next: MailSearch) => void
}) {
  const { t } = useTranslation()
  const me = useMe()
  const mailboxes = useMailboxes()
  // The list holds only what she reads: her own, and team mailboxes where she reads
  // mail (`mail.read`, decided by the server); her own only while she may connect.
  const connects = me?.permissions.includes('mail.connect') ?? false
  const readable = (mailboxes.data ?? []).filter((box) => box.ownership === 'space' || connects)
  const chosen = readable.find((box) => box.id === search.mailbox) ?? readable[0]
  const space = useQuery({
    ...spaceQuery(chosen?.space_id ?? ''),
    enabled: Boolean(chosen?.space_id),
  })
  const header = (
    <PageHeader title={t('mail.page.title')} description={t('mail.page.description')} />
  )
  if (mailboxes.isPending)
    return (
      <>
        {header}
        <LoadingState rows={3} />
      </>
    )
  if (mailboxes.isError) {
    return (
      <>
        {header}
        <ErrorState error={mailboxes.error} onRetry={() => void mailboxes.refetch()} />
      </>
    )
  }
  const box = chosen
  if (!box) {
    return (
      <>
        {header}
        {hasPermission(me, 'mail.connect') ? (
          <EmptyState text={t('mail.page.none')}>
            <Link to="/profile" className="underline underline-offset-2">
              {t('mail.page.toProfile')}
            </Link>
          </EmptyState>
        ) : (
          <SwitchedOff area="mail" />
        )}
      </>
    )
  }
  const abilities = mailboxAbilities(me, box, space.data?.my_role ?? null)
  const view = search.view ?? (search.draft ? 'drafts' : 'inbox')
  const go = (next: MailSearch) => onNavigate({ mailbox: box.id, ...next })
  return (
    <>
      {header}
      <div className="mb-4 flex flex-wrap items-end gap-3">
        {readable.length > 1 && (
          <label className="flex max-w-80 min-w-0 flex-col gap-1 text-sm">
            {t('mail.page.mailbox')}
            <NativeSelect value={box.id} onChange={(e) => onNavigate({ mailbox: e.target.value })}>
              {readable.map((one) => (
                <option key={one.id} value={one.id}>
                  {mailboxName(t, one)}
                </option>
              ))}
            </NativeSelect>
          </label>
        )}
        <div role="group" className="flex gap-1">
          <Button
            size="sm"
            variant={view === 'inbox' ? 'secondary' : 'ghost'}
            aria-pressed={view === 'inbox'}
            onClick={() => go({ view: 'inbox' })}
          >
            {t('mail.page.inbox')}
          </Button>
          <Button
            size="sm"
            variant={view === 'drafts' ? 'secondary' : 'ghost'}
            aria-pressed={view === 'drafts'}
            onClick={() => go({ view: 'drafts' })}
          >
            {t('mail.page.drafts')}
          </Button>
        </div>
        {abilities.send && usable(box) && (
          <NewDraft mailboxId={box.id} onMade={(draft) => go({ view: 'drafts', draft })} />
        )}
      </div>
      {!usable(box) ? (
        <p className="text-sm text-muted-foreground">
          {t('mail.page.resting', { state: stateText(t, box) })}
        </p>
      ) : view === 'drafts' ? (
        <div className="grid gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
          <DraftList
            mailboxId={box.id}
            selected={search.draft ?? null}
            onOpen={(draft) => go({ view: 'drafts', draft })}
          />
          {search.draft && (
            <DraftEditor
              draftId={search.draft}
              mailbox={box}
              onGone={() => go({ view: 'drafts' })}
            />
          )}
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
          <div className="flex flex-col gap-3">
            <SearchForm key={search.q ?? ''} q={search.q ?? ''} onSearch={(q) => go({ q })} />
            <MessageList
              mailboxId={box.id}
              q={search.q ?? ''}
              selected={search.mail ?? null}
              onOpen={(mail) => go({ q: search.q, mail })}
            />
          </div>
          {search.mail ? (
            <MessageView
              key={search.mail}
              mailboxId={box.id}
              remoteId={search.mail}
              sends={abilities.send}
              onDraft={(draft) => go({ view: 'drafts', draft })}
              onClose={() => go({ q: search.q })}
            />
          ) : (
            <p className="text-sm text-muted-foreground">{t('mail.page.pick')}</p>
          )}
        </div>
      )}
    </>
  )
}

function SearchForm({ q, onSearch }: { q: string; onSearch: (q: string | undefined) => void }) {
  const { t } = useTranslation()
  const [text, setText] = useState(q)
  const submit = (event: FormEvent) => {
    event.preventDefault()
    onSearch(text.trim() || undefined)
  }
  return (
    <form role="search" className="flex gap-2" onSubmit={submit}>
      <Input
        aria-label={t('mail.search.label')}
        placeholder={t('mail.search.placeholder')}
        maxLength={200}
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      <Button type="submit" size="sm" variant="outline">
        {t('mail.search.submit')}
      </Button>
      {q && (
        <Button type="button" size="sm" variant="ghost" onClick={() => onSearch(undefined)}>
          {t('mail.search.clear')}
        </Button>
      )}
    </form>
  )
}

function NewDraft({ mailboxId, onMade }: { mailboxId: string; onMade: (draftId: string) => void }) {
  const { t } = useTranslation()
  const { create } = useDraftMutations(mailboxId)
  return (
    <div className="flex flex-col gap-1">
      <Button
        size="sm"
        disabled={create.isPending}
        onClick={() =>
          create.mutate(
            { to: [], cc: [], subject: '', text: '' },
            { onSuccess: (draft) => onMade(draft.id) },
          )
        }
      >
        {t('mail.page.newDraft')}
      </Button>
      <SaveError error={create.error} />
    </div>
  )
}
