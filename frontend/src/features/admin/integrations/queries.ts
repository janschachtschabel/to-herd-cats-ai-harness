import { queryOptions, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { meQuery } from '@/features/auth/queries'
import { api, unwrap, type Schemas } from '@/lib/api'
import { pagedQuery, usePaged } from '@/lib/paging'

export type IntegrationSettings = Schemas['IntegrationSettingsOut']
export type DriveAppAdmin = Schemas['ClientOut']
export type AdminDriveAccount = Schemas['DriveAdminAccountOut']

export const integrationKeys = {
  settings: ['admin', 'integration-settings'] as const,
  driveApps: ['admin', 'drive', 'apps'] as const,
  driveAccounts: ['admin', 'drive', 'accounts'] as const,
}

/** The organisation's switches for Google Drive and mailboxes (read with either
 *  manage right). */
export const integrationSettingsQuery = queryOptions({
  queryKey: integrationKeys.settings,
  queryFn: async (): Promise<IntegrationSettings> =>
    unwrap(await api.GET('/api/admin/integration-settings')),
})

export function useIntegrationSettings() {
  return useQuery(integrationSettingsQuery)
}

/** Saves the switches named (one left out stays; each needs its own manage right) at
 *  the version read (409 `integrations.settings_version_conflict`); `drive.connect`
 *  and `mail.connect` follow the switches, so `/auth/me` is read again. */
export function useSaveIntegrationSettings() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: Schemas['IntegrationSettingsIn']) =>
      unwrap(await api.PUT('/api/admin/integration-settings', { body })),
    onSuccess: (saved) => {
      queryClient.setQueryData(integrationKeys.settings, saved)
      void queryClient.invalidateQueries({ queryKey: meQuery.queryKey })
    },
  })
}

export interface Switches {
  drive_enabled: boolean
  mail_enabled: boolean
  obsidian_enabled: boolean
}

const NAMES = ['drive_enabled', 'mail_enabled', 'obsidian_enabled'] as const

/** The switches the person touched that differ from the row as it stands now (after a
 *  409's reload, the fresh one), at `version`: a switch she left alone is never sent
 *  (nor one she may not set, which she cannot touch), review M11 R7-2. */
export function settingsBody(
  stored: Switches,
  touched: Partial<Switches>,
  version: number,
): Schemas['IntegrationSettingsIn'] {
  const body: Schemas['IntegrationSettingsIn'] = { version }
  for (const name of NAMES) {
    const value = touched[name]
    if (value !== undefined && value !== stored[name]) body[name] = value
  }
  return body
}

export function shownSwitches(stored: Switches, touched: Partial<Switches>): Switches {
  return {
    drive_enabled: touched.drive_enabled ?? stored.drive_enabled,
    mail_enabled: touched.mail_enabled ?? stored.mail_enabled,
    obsidian_enabled: touched.obsidian_enabled ?? stored.obsidian_enabled,
  }
}

const driveAppsQuery = pagedQuery(integrationKeys.driveApps, async (cursor) =>
  unwrap(
    await api.GET('/api/admin/drive/oauth-clients', { params: { query: { cursor, limit: 100 } } }),
  ),
)

const driveAccountsQuery = pagedQuery(integrationKeys.driveAccounts, async (cursor) =>
  unwrap(await api.GET('/api/admin/drive-accounts', { params: { query: { cursor, limit: 50 } } })),
)

/** The Drive apps (`drive.manage`; their secret never comes back) and every Drive
 *  connection of the organisation without content (ownership, name, state, a code). */
export function useAdminDrive() {
  return { apps: usePaged(driveAppsQuery), accounts: usePaged(driveAccountsQuery) }
}

/** A Drive app from the template (the secret forgotten once sent, `gcTime: 0`), an
 *  app removed at its version, and a connection disconnected by the administration
 *  (revoked at Google without reading; audited). */
export function useAdminDriveMutations() {
  const queryClient = useQueryClient()
  const refreshApps = () =>
    void queryClient.invalidateQueries({ queryKey: integrationKeys.driveApps })
  const createApp = useMutation({
    gcTime: 0,
    mutationFn: async (body: Schemas['DriveGoogleAppIn']) =>
      unwrap(await api.POST('/api/admin/drive/oauth-clients/google', { body })),
    onSuccess: refreshApps,
  })
  const removeApp = useMutation({
    mutationFn: async (app: Pick<DriveAppAdmin, 'id' | 'version'>) =>
      unwrap(
        await api.DELETE('/api/admin/drive/oauth-clients/{client_id}', {
          params: { path: { client_id: app.id }, query: { version: app.version } },
        }),
      ),
    onSettled: refreshApps,
  })
  const disconnect = useMutation({
    mutationFn: async (account: AdminDriveAccount) =>
      unwrap(
        await api.POST('/api/admin/drive-accounts/{account_id}/disconnect', {
          params: { path: { account_id: account.id } },
        }),
      ),
    onSettled: () =>
      void queryClient.invalidateQueries({ queryKey: integrationKeys.driveAccounts }),
  })
  return { createApp, removeApp, disconnect, reloadApps: refreshApps }
}
