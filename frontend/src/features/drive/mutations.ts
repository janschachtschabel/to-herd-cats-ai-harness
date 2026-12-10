import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useRef } from 'react'
import { api, unwrap, type Schemas } from '@/lib/api'
import { driveKeys, googleKeys } from './keys'
import type { DriveAccount, DriveLink } from './queries'
import type { DriveTarget } from './target'

/** Where the consent at Google comes back to (`/drive/connected`): the page the person
 *  started from, so that page can take her back. */
export const RETURN_KEY = 'herd.drive.return'

function toConsent(started: Schemas['DriveStartedOut']) {
  try {
    sessionStorage.setItem(RETURN_KEY, window.location.pathname)
  } catch {
    // Storage refused: the connected page links to the profile instead.
  }
  window.location.assign(started.authorization_url)
}

/** Connecting her own Drive (`spaceId` null) or a space's (`drive.moderate`) through one
 *  of the organisation's Drive apps, then off to Google for the consent. The row made
 *  waits as `needs_reconnect` until the consent comes back; pressing again for the same
 *  app asks the consent for that row (`reconnect` at its version) and makes no second. */
export function useConnectDrive(spaceId: string | null) {
  const queryClient = useQueryClient()
  const made = useRef<{ appId: string; account: DriveAccount } | null>(null)
  return useMutation({
    mutationFn: async (appId: string) => {
      const earlier = made.current?.appId === appId ? made.current.account : null
      const started = earlier
        ? unwrap(
            await api.POST('/api/drive/accounts/{account_id}/reconnect', {
              params: { path: { account_id: earlier.id } },
              body: { version: earlier.version, oauth_client_id: appId },
            }),
          )
        : spaceId
          ? unwrap(
              await api.POST('/api/spaces/{space_id}/drive-account', {
                params: { path: { space_id: spaceId } },
                body: { oauth_client_id: appId },
              }),
            )
          : unwrap(await api.POST('/api/drive/accounts', { body: { oauth_client_id: appId } }))
      made.current = { appId, account: started.account }
      void queryClient.invalidateQueries({ queryKey: driveKeys.all })
      return started
    },
    onSuccess: toConsent,
  })
}

/** What one does with a connection: connect it again (the same Google account; an app
 *  named when its access is gone), rename it and disconnect it, each at its version. */
export function useAccountMutations() {
  const queryClient = useQueryClient()
  const refresh = () => void queryClient.invalidateQueries({ queryKey: driveKeys.all })
  const path = (account: DriveAccount) => ({ path: { account_id: account.id } })
  const reconnect = useMutation({
    mutationFn: async ({ account, appId }: { account: DriveAccount; appId: string | null }) =>
      unwrap(
        await api.POST('/api/drive/accounts/{account_id}/reconnect', {
          params: path(account),
          body: { version: account.version, oauth_client_id: appId },
        }),
      ),
    onSuccess: toConsent,
    onError: refresh,
  })
  const rename = useMutation({
    mutationFn: async ({ account, label }: { account: DriveAccount; label: string }) =>
      unwrap(
        await api.PATCH('/api/drive/accounts/{account_id}', {
          params: path(account),
          body: { label, version: account.version },
        }),
      ),
    onSettled: refresh,
  })
  const disconnect = useMutation({
    mutationFn: async (account: DriveAccount) =>
      unwrap(
        await api.DELETE('/api/drive/accounts/{account_id}', {
          params: { ...path(account), query: { version: account.version } },
        }),
      ),
    // Links stay with their titles; the lists show the connection gone.
    onSettled: refresh,
  })
  return { reconnect, rename, disconnect }
}

/** Attaching a file or folder to a target through one of the person's connections (or
 *  the space's), optionally locked for AI. */
export function useAttach(target: DriveTarget) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: Schemas['DriveLinkIn']) => {
      if (target.kind === 'page') {
        return unwrap(
          await api.POST('/api/pages/{page_id}/drive-links', {
            params: { path: { page_id: target.key } },
            body,
          }),
        )
      }
      if (target.kind === 'ticket') {
        return unwrap(
          await api.POST('/api/tickets/{number}/drive-links', {
            params: { path: { number: target.number } },
            body,
          }),
        )
      }
      return unwrap(
        await api.POST('/api/spaces/{space_id}/drive-links', {
          params: { path: { space_id: target.key } },
          body,
        }),
      )
    },
    onSuccess: () =>
      void queryClient.invalidateQueries({ queryKey: driveKeys.targetLinks(target) }),
  })
}

/** What one does with a link, each at its version where it changes it: the title as
 *  Google names the file now, a folder walked again (for the search), the AI lock
 *  (`drive.moderate`) and detaching it. Any answer reads the links again. */
export function useLinkMutations() {
  const queryClient = useQueryClient()
  const refresh = () => void queryClient.invalidateQueries({ queryKey: driveKeys.links })
  const path = (link: DriveLink) => ({ path: { link_id: link.id } })
  const refreshTitle = useMutation({
    mutationFn: async (link: DriveLink) =>
      unwrap(
        await api.POST('/api/drive/links/{link_id}/title', {
          params: path(link),
          body: { version: link.version },
        }),
      ),
    onSettled: (_saved, _error, link) => {
      refresh()
      queryClient.removeQueries({ queryKey: googleKeys.details(link.id) })
    },
  })
  const rewalk = useMutation({
    mutationFn: async (link: DriveLink) =>
      unwrap(
        await api.POST('/api/drive/links/{link_id}/walk', {
          params: path(link),
          body: { version: link.version },
        }),
      ),
    onSettled: refresh,
  })
  const lock = useMutation({
    mutationFn: async ({ link, noAi }: { link: DriveLink; noAi: boolean }) =>
      unwrap(
        await api.PATCH('/api/drive/links/{link_id}', {
          params: path(link),
          body: { no_ai: noAi, version: link.version },
        }),
      ),
    onSettled: refresh,
  })
  const detach = useMutation({
    mutationFn: async (link: DriveLink) =>
      unwrap(await api.DELETE('/api/drive/links/{link_id}', { params: path(link) })),
    onSettled: refresh,
  })
  return { refreshTitle, rewalk, lock, detach }
}
