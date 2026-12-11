import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { pagedQuery, usePaged } from '@/lib/paging'

export type MailAppAdmin = Schemas['ClientOut']
export type AdminMailbox = Schemas['MailboxAdminOut']

export const mailAdminKeys = {
  apps: ['admin', 'mail', 'apps'] as const,
  mailboxes: ['admin', 'mail', 'mailboxes'] as const,
}

const mailAppsQuery = pagedQuery(mailAdminKeys.apps, async (cursor) =>
  unwrap(
    await api.GET('/api/admin/mail/oauth-clients', { params: { query: { cursor, limit: 100 } } }),
  ),
)

const mailboxesQuery = pagedQuery(mailAdminKeys.mailboxes, async (cursor) =>
  unwrap(await api.GET('/api/admin/mailboxes', { params: { query: { cursor, limit: 50 } } })),
)

/** The Gmail apps (`mail.manage`; their secret never comes back) and every mailbox of
 *  the organisation without content (ownership, kind, the IMAP host, a team mailbox's
 *  address, state and a code; never a person's address, decision 3). */
export function useAdminMail() {
  return { apps: usePaged(mailAppsQuery), mailboxes: usePaged(mailboxesQuery) }
}

/** A Gmail app from the template (the secret forgotten once sent, `gcTime: 0`), an
 *  app removed at its version, and a mailbox disconnected by the administration
 *  (Gmail revoked without reading; audited). */
export function useAdminMailMutations() {
  const queryClient = useQueryClient()
  const reloadApps = () => void queryClient.invalidateQueries({ queryKey: mailAdminKeys.apps })
  const createApp = useMutation({
    gcTime: 0,
    mutationFn: async (body: Schemas['MailGoogleAppIn']) =>
      unwrap(await api.POST('/api/admin/mail/oauth-clients/google', { body })),
    onSuccess: reloadApps,
  })
  const removeApp = useMutation({
    mutationFn: async (app: Pick<MailAppAdmin, 'id' | 'version'>) =>
      unwrap(
        await api.DELETE('/api/admin/mail/oauth-clients/{client_id}', {
          params: { path: { client_id: app.id }, query: { version: app.version } },
        }),
      ),
    onSettled: reloadApps,
  })
  const disconnect = useMutation({
    mutationFn: async (mailbox: AdminMailbox) =>
      unwrap(
        await api.POST('/api/admin/mailboxes/{mailbox_id}/disconnect', {
          params: { path: { mailbox_id: mailbox.id } },
        }),
      ),
    onSettled: () => void queryClient.invalidateQueries({ queryKey: mailAdminKeys.mailboxes }),
  })
  return { createApp, removeApp, disconnect, reloadApps }
}
