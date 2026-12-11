import { queryOptions, useQuery } from '@tanstack/react-query'
import { api, ApiError, unwrap, type Page, type Schemas } from '@/lib/api'
import { useMe } from '@/features/auth/queries'
import { pagedQuery, usePaged } from '@/lib/paging'
import { mailKeys, providerKeys } from './keys'

export type Mailbox = Schemas['MailboxOut']
export type MailApp = Schemas['MailAppOut']
export type ListedMail = Schemas['ListedMailOut']
export type Mail = Schemas['MailOut']
export type MailAddress = Schemas['MailAddressOut']
export type Draft = Schemas['DraftOut']
export type DraftPerson = Schemas['DraftPersonOut']
export type MailRef = Schemas['MailRefOut']

/** Every answer of the API is an answer, never asked again on its own: a refusal, and
 *  a 5xx too (a 502 is the mail server's; what asks it counts against the person's 120
 *  asks in 10 minutes, 429 `mail.limited`). Only a request that got no answer is tried
 *  once more. */
export function retryMail(failures: number, error: Error): boolean {
  if (error instanceof ApiError) return false
  return failures < 1
}

/** What asks the mail server is asked only when the person opens it, and again only
 *  when she asks again. */
const ASKED_ONCE = { retry: retryMail, staleTime: Infinity, refetchOnReconnect: false } as const

async function everyPage<T>(fetchPage: (cursor?: string) => Promise<Page<T>>): Promise<T[]> {
  const items: T[] = []
  let cursor: string | undefined
  do {
    const found = await fetchPage(cursor)
    items.push(...found.items)
    cursor = found.next_cursor ?? undefined
  } while (cursor)
  return items
}

export const mailboxesQuery = queryOptions({
  queryKey: mailKeys.mailboxes,
  queryFn: () =>
    everyPage(async (cursor) =>
      unwrap(await api.GET('/api/mailboxes', { params: { query: { cursor, limit: 100 } } })),
    ),
  retry: retryMail,
})

/** My own mailboxes and the team mailboxes of the spaces I read mail in (never by
 *  admin power; at most three each, so read whole). */
export function useMailboxes({ enabled = true } = {}) {
  return useQuery({ ...mailboxesQuery, enabled })
}

/** The mail apps one connects Gmail through (`mail.connect`): id and name only. */
export function useMailApps({ enabled = true } = {}) {
  return useQuery({
    queryKey: mailKeys.apps,
    queryFn: () =>
      everyPage(async (cursor) =>
        unwrap(await api.GET('/api/mail/apps', { params: { query: { cursor, limit: 100 } } })),
      ),
    enabled,
    retry: retryMail,
  })
}

const path = (mailboxId: string) => ({ mailbox_id: mailboxId })

/** A mailbox's inbox, newest first, asked from its server when the person opens the
 *  mailbox; „Weitere laden“ asks for the next page. Nothing of it is stored. */
export function useInbox(mailboxId: string, { enabled = true } = {}) {
  return usePaged({
    ...pagedQuery<ListedMail>(providerKeys.inbox(mailboxId), async (cursor) =>
      unwrap(
        await api.GET('/api/mailboxes/{mailbox_id}/messages', {
          params: { path: path(mailboxId), query: { cursor, limit: 50 } },
        }),
      ),
    ),
    ...ASKED_ONCE,
    enabled,
  })
}

/** The mailbox searched for `q` (the last year), only once the person searched. */
export function useMailSearch(mailboxId: string, q: string) {
  return usePaged({
    ...pagedQuery<ListedMail>(providerKeys.search(mailboxId, q), async (cursor) =>
      unwrap(
        await api.GET('/api/mailboxes/{mailbox_id}/messages/search', {
          params: { path: path(mailboxId), query: { q, cursor, limit: 50 } },
        }),
      ),
    ),
    ...ASKED_ONCE,
    enabled: q.length > 0,
  })
}

/** One mail as text, asked when it is opened. */
export function useMessage(mailboxId: string, remoteId: string | null) {
  return useQuery({
    queryKey: providerKeys.message(mailboxId, remoteId ?? ''),
    queryFn: async () =>
      unwrap(
        await api.GET('/api/mailboxes/{mailbox_id}/messages/{remote_id}', {
          params: { path: { ...path(mailboxId), remote_id: remoteId ?? '' } },
        }),
      ),
    ...ASKED_ONCE,
    enabled: remoteId !== null,
  })
}

/** Where an attachment is downloaded (the session's cookie goes along; scanned first). */
export function attachmentUrl(mailboxId: string, remoteId: string, index: number): string {
  const remote = encodeURIComponent(remoteId)
  return `/api/mailboxes/${encodeURIComponent(mailboxId)}/messages/${remote}/attachments/${index}`
}

/** A mailbox's drafts (not discarded), newest first: stored, so refreshed freely. */
export function useDrafts(mailboxId: string, { enabled = true } = {}) {
  return usePaged({
    ...pagedQuery<Draft>(mailKeys.mailboxDrafts(mailboxId), async (cursor) =>
      unwrap(
        await api.GET('/api/mailboxes/{mailbox_id}/drafts', {
          params: { path: path(mailboxId), query: { cursor, limit: 50 } },
        }),
      ),
    ),
    retry: retryMail,
    enabled,
  })
}

/** One draft as stored now. */
export function useDraft(draftId: string | null) {
  return useQuery({
    queryKey: mailKeys.draft(draftId ?? ''),
    queryFn: async () =>
      unwrap(
        await api.GET('/api/mail/drafts/{draft_id}', {
          params: { path: { draft_id: draftId ?? '' } },
        }),
      ),
    enabled: draftId !== null,
    retry: retryMail,
    // A send under way settles within a minute or two: look again until it has.
    refetchInterval: (query) => (query.state.data?.state === 'sending' ? 2_000 : false),
  })
}

/** The mails a ticket was made of or answered with („Aus E-Mail“), oldest first; the
 *  original only where `can_open`. */
export function useMailRefs(ticketNumber: number) {
  return usePaged({
    ...pagedQuery<MailRef>(mailKeys.ticketRefs(ticketNumber), async (cursor) =>
      unwrap(
        await api.GET('/api/tickets/{number}/mail-refs', {
          params: { path: { number: ticketNumber }, query: { cursor, limit: 50 } },
        }),
      ),
    ),
    retry: retryMail,
  })
}

/** Whether she reads any mailbox (the menu's „E-Mail“): a team mailbox listed (only
 *  where she reads mail), or her own while she holds `mail.connect`. The list is asked
 *  once for every signed-in person (one page, never a provider): only the server knows
 *  whether a team mailbox is hers to read (review M11 R16-6). */
export function useReadsMail(): boolean {
  const me = useMe()
  const mailboxes = useMailboxes({ enabled: me !== undefined && me !== null })
  return (mailboxes.data ?? []).some(
    (box) => box.ownership === 'space' || (me?.permissions.includes('mail.connect') ?? false),
  )
}
