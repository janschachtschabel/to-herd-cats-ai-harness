import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useRef } from 'react'
import { api, unwrap, type Schemas } from '@/lib/api'
import { mailKeys, providerKeys } from './keys'
import type { Draft, Mailbox } from './queries'

/** Where Google's consent comes back to (`/mail/connected`): the page the person
 *  started from, so that page can take her back. */
export const RETURN_KEY = 'herd.mail.return'

function toConsent(connected: Schemas['MailboxConnectedOut']) {
  if (!connected.authorization_url) return
  try {
    sessionStorage.setItem(RETURN_KEY, window.location.pathname)
  } catch {
    // Storage refused: the connected page links to the profile instead.
  }
  window.location.assign(connected.authorization_url)
}

export type ImapIn = Omit<Schemas['MailboxImapIn'], 'kind'>
export type MailboxChange = Omit<Schemas['MailboxChangeIn'], 'version'>

/** Connecting an IMAP mailbox: her own (`spaceId` null) or a space's (`mail.moderate`).
 *  The server asks the mail servers before it stores anything; the password goes only
 *  in this request, so the mutation keeps nothing once it is done (`gcTime` 0). */
export function useConnectImap(spaceId: string | null) {
  const queryClient = useQueryClient()
  return useMutation({
    gcTime: 0,
    mutationFn: async (body: ImapIn) => {
      const sent = { ...body, kind: 'imap' as const }
      return unwrap(
        spaceId
          ? await api.POST('/api/spaces/{space_id}/mailboxes', {
              params: { path: { space_id: spaceId } },
              body: sent,
            })
          : await api.POST('/api/mailboxes', { body: sent }),
      )
    },
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: mailKeys.mailboxes }),
  })
}

/** Connecting Gmail through one of the organisation's mail apps, then off to Google
 *  for the consent. The row made waits as `needs_reconnect` until the consent comes
 *  back; pressing again for the same app asks the consent for that row and makes no
 *  second (as Drive's `useConnectDrive`). */
export function useConnectGmail(spaceId: string | null) {
  const queryClient = useQueryClient()
  const made = useRef<{ appId: string; mailbox: Mailbox } | null>(null)
  return useMutation({
    mutationFn: async ({ appId, label }: { appId: string; label: string | null }) => {
      const earlier = made.current?.appId === appId ? made.current.mailbox : null
      const body = { kind: 'gmail' as const, oauth_client_id: appId, label }
      const connected = earlier
        ? unwrap(
            await api.POST('/api/mailboxes/{mailbox_id}/reconnect', {
              params: { path: { mailbox_id: earlier.id } },
              body: { version: earlier.version, oauth_client_id: appId },
            }),
          )
        : unwrap(
            spaceId
              ? await api.POST('/api/spaces/{space_id}/mailboxes', {
                  params: { path: { space_id: spaceId } },
                  body,
                })
              : await api.POST('/api/mailboxes', { body }),
          )
      made.current = { appId, mailbox: connected.mailbox }
      void queryClient.invalidateQueries({ queryKey: mailKeys.mailboxes })
      return connected
    },
    onSuccess: toConsent,
  })
}

/** What one does with a mailbox, each at its version: change it (a new server, port,
 *  security or user name needs the password again; the intake switch too), check it
 *  now, connect it again (a password, or an app for Gmail) and let it go. Every answer
 *  reads the mailboxes again; a check, a change of route and connecting again also
 *  forget what was asked of its server. */
export function useMailboxMutations() {
  const queryClient = useQueryClient()
  const refresh = (mailbox?: Mailbox) => {
    void queryClient.invalidateQueries({ queryKey: mailKeys.mailboxes })
    if (mailbox) queryClient.removeQueries({ queryKey: providerKeys.mailbox(mailbox.id) })
  }
  const path = (mailbox: Mailbox) => ({ path: { mailbox_id: mailbox.id } })
  const change = useMutation({
    gcTime: 0,
    mutationFn: async ({ mailbox, body }: { mailbox: Mailbox; body: MailboxChange }) =>
      unwrap(
        await api.PATCH('/api/mailboxes/{mailbox_id}', {
          params: path(mailbox),
          body: { ...body, version: mailbox.version },
        }),
      ),
    onSettled: (_saved, _error, { mailbox }) => refresh(mailbox),
  })
  const check = useMutation({
    mutationFn: async (mailbox: Mailbox) =>
      unwrap(await api.POST('/api/mailboxes/{mailbox_id}/check', { params: path(mailbox) })),
    onSettled: (_saved, _error, mailbox) => refresh(mailbox),
  })
  const reconnect = useMutation({
    gcTime: 0,
    mutationFn: async ({
      mailbox,
      password = null,
      appId = null,
    }: {
      mailbox: Mailbox
      password?: string | null
      appId?: string | null
    }) =>
      unwrap(
        await api.POST('/api/mailboxes/{mailbox_id}/reconnect', {
          params: path(mailbox),
          body: { version: mailbox.version, password, oauth_client_id: appId },
        }),
      ),
    onSuccess: toConsent,
    onSettled: (_saved, _error, { mailbox }) => refresh(mailbox),
  })
  const disconnect = useMutation({
    mutationFn: async (mailbox: Mailbox) =>
      unwrap(
        await api.DELETE('/api/mailboxes/{mailbox_id}', {
          params: { ...path(mailbox), query: { version: mailbox.version } },
        }),
      ),
    onSettled: (_saved, _error, mailbox) => refresh(mailbox),
  })
  return { change, check, reconnect, disconnect }
}

/** A reply to a mail (`all`: to everyone it went to), made as a draft; from a ticket
 *  the mail ref it answers (`mail_ref_id`). */
export function useReply(mailboxId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({
      remoteId,
      all,
      mailRefId = null,
    }: {
      remoteId: string
      all: boolean
      mailRefId?: string | null
    }) =>
      unwrap(
        await api.POST('/api/mailboxes/{mailbox_id}/messages/{remote_id}/reply', {
          params: { path: { mailbox_id: mailboxId, remote_id: remoteId } },
          body: { all, mail_ref_id: mailRefId },
        }),
      ),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: mailKeys.drafts }),
  })
}

export type DraftFields = Schemas['DraftIn']

/** Making, saving and discarding drafts, each saved at its version (409 keeps what
 *  she typed: the caller reloads the draft and offers it again). */
export function useDraftMutations(mailboxId: string) {
  const queryClient = useQueryClient()
  const refresh = (draft?: Draft) => {
    void queryClient.invalidateQueries({ queryKey: mailKeys.mailboxDrafts(mailboxId) })
    if (draft) void queryClient.invalidateQueries({ queryKey: mailKeys.draft(draft.id) })
  }
  const create = useMutation({
    mutationFn: async (body: DraftFields) =>
      unwrap(
        await api.POST('/api/mailboxes/{mailbox_id}/drafts', {
          params: { path: { mailbox_id: mailboxId } },
          body,
        }),
      ),
    onSettled: () => refresh(),
  })
  const save = useMutation({
    mutationFn: async ({ draft, body }: { draft: Draft; body: DraftFields }) =>
      unwrap(
        await api.PATCH('/api/mail/drafts/{draft_id}', {
          params: { path: { draft_id: draft.id } },
          body: { ...body, version: draft.version },
        }),
      ),
    onSuccess: (saved) => queryClient.setQueryData(mailKeys.draft(saved.id), saved),
    onSettled: (_saved, error, { draft }) => refresh(error ? draft : undefined),
  })
  const discard = useMutation({
    mutationFn: async (draft: Draft) =>
      unwrap(
        await api.DELETE('/api/mail/drafts/{draft_id}', {
          params: { path: { draft_id: draft.id }, query: { version: draft.version } },
        }),
      ),
    onSettled: (_gone, _error, draft) => refresh(draft),
  })
  return { create, save, discard }
}

/** Sending a draft (`send`) or sending it once more after its outcome stayed unknown
 *  or it failed (`resend`, the same Message-ID), at the version she saw. */
export function useSendDraft() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ draft, again }: { draft: Draft; again: boolean }) =>
      unwrap(
        again
          ? await api.POST('/api/mail/drafts/{draft_id}/resend', {
              params: { path: { draft_id: draft.id } },
              body: { version: draft.version },
            })
          : await api.POST('/api/mail/drafts/{draft_id}/send', {
              params: { path: { draft_id: draft.id } },
              body: { version: draft.version },
            }),
      ),
    onSuccess: (sent) => queryClient.setQueryData(mailKeys.draft(sent.id), sent),
    onSettled: (_sent, _error, { draft }) => {
      void queryClient.invalidateQueries({ queryKey: mailKeys.drafts })
      void queryClient.invalidateQueries({ queryKey: mailKeys.draft(draft.id) })
    },
  })
}

export type TakeOverTarget =
  | { kind: 'ticket'; spaceId: string }
  | { kind: 'thread'; conversationId: string; threadRootId: string | null }

/** Taking a mail over: into a new ticket of a space, or as a message into a
 *  conversation (a thread when its root is named). The mail is read again for it. */
export function useTakeOver(mailboxId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ remoteId, target }: { remoteId: string; target: TakeOverTarget }) => {
      const params = { path: { mailbox_id: mailboxId, remote_id: remoteId } }
      return unwrap(
        target.kind === 'ticket'
          ? await api.POST('/api/mailboxes/{mailbox_id}/messages/{remote_id}/ticket', {
              params,
              body: { space_id: target.spaceId },
            })
          : await api.POST('/api/mailboxes/{mailbox_id}/messages/{remote_id}/thread', {
              params,
              body: {
                conversation_id: target.conversationId,
                thread_root_id: target.threadRootId,
              },
            }),
      )
    },
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: mailKeys.refs }),
  })
}
