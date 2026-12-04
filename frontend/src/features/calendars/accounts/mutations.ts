import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useRef } from 'react'
import { meQuery } from '@/features/auth/queries'
import { api, ApiError, unwrap, type Schemas } from '@/lib/api'
import { calendarKeys } from '../keys'
import type { Account } from './queries'

/** Where the browser goes for the person's consent at Google: the authorization
 *  address the API made (it comes back to `/calendar/accounts?status=…`). */
async function authorize(accountId: string): Promise<string> {
  const out = unwrap(
    await api.POST('/api/calendar/accounts/{account_id}/authorize', {
      params: { path: { account_id: accountId } },
    }),
  )
  return out.authorization_url
}

function toConsent(url: string) {
  window.location.assign(url)
}

/** Finding a CalDAV server and connecting it. The password lives only in the form's
 *  state and these mutations' variables, which are forgotten once they are done
 *  (`gcTime: 0`); it is never shown again. */
export function useCalDavConnect() {
  const queryClient = useQueryClient()
  // The typed address may hold credentials (`https://user:pass@host`, refused by the
  // server): forgotten once done too (R17-10).
  const discover = useMutation({
    gcTime: 0,
    mutationFn: async (url: string) =>
      unwrap(await api.POST('/api/calendar/accounts/caldav/discovery', { body: { url } })),
  })
  const connect = useMutation({
    gcTime: 0,
    mutationFn: async (body: Schemas['AccountCreate']) =>
      unwrap(await api.POST('/api/calendar/accounts', { body })),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: calendarKeys.accounts }),
  })
  return { discover, connect }
}

/** A Google account through one of the organisation's calendar apps: made, then off to
 *  Google for the consent (the account waits until it comes back). The account made
 *  is remembered for its app, so pressing again after a failed authorize only asks
 *  for the consent again and makes no second account (R17-3). */
export function useGoogleConnect() {
  const queryClient = useQueryClient()
  const made = useRef<{ appId: string; accountId: string } | null>(null)
  return useMutation({
    mutationFn: async (appId: string) => {
      if (made.current?.appId !== appId) {
        const account = unwrap(
          await api.POST('/api/calendar/accounts', {
            body: { provider: 'google', oauth_client_id: appId },
          }),
        )
        made.current = { appId, accountId: account.id }
        void queryClient.invalidateQueries({ queryKey: calendarKeys.accounts })
      }
      return authorize(made.current.accountId)
    },
    onSuccess: toConsent,
  })
}

/** What the person does with one of her accounts: sync now, her own pause (at its
 *  version), Google's consent again, a CalDAV account's new app password (at its
 *  version; forgotten once done), the target for invitations (at its version) and
 *  disconnecting (its calendars kept as local ones or removed with their events). */
export function useAccountMutations() {
  const queryClient = useQueryClient()
  const refresh = () => void queryClient.invalidateQueries({ queryKey: calendarKeys.accounts })
  const refreshAll = () => void queryClient.invalidateQueries({ queryKey: calendarKeys.all })
  const path = (id: string) => ({ params: { path: { account_id: id } } })
  const syncNow = useMutation({
    mutationFn: async (id: string) =>
      unwrap(await api.POST('/api/calendar/accounts/{account_id}/sync', path(id))),
    onSettled: refresh,
  })
  const pause = useMutation({
    mutationFn: async ({ account, paused }: { account: Account; paused: boolean }) =>
      unwrap(
        await api.PUT('/api/calendar/accounts/{account_id}', {
          ...path(account.id),
          body: { paused, version: account.version },
        }),
      ),
    // Any answer reads the account again: a stale version (the switch or her standing
    // changed it meanwhile; a paused account is not polled) shows the fresh one (R17-2).
    onSettled: refresh,
  })
  const consent = useMutation({ mutationFn: authorize, onSuccess: toConsent })
  const setAccess = useMutation({
    gcTime: 0,
    mutationFn: async ({ id, body }: { id: string; body: Schemas['AccessIn'] }) =>
      unwrap(await api.PUT('/api/calendar/accounts/{account_id}/access', { ...path(id), body })),
    onSuccess: refresh,
  })
  // Any answer reloads the account: a stale version brings the fresh one, so her choice
  // can go again as it stands; a 403 means `calendar.sync` went, so `/auth/me` too.
  const copyTarget = useMutation({
    mutationFn: async ({ account, linkId }: { account: Account; linkId: string | null }) =>
      unwrap(
        await api.PUT('/api/calendar/accounts/{account_id}/copy-target', {
          ...path(account.id),
          body: { link_id: linkId, version: account.version },
        }),
      ),
    onSuccess: refresh,
    onError: (error) => {
      if (error instanceof ApiError && error.status === 403)
        void queryClient.invalidateQueries({ queryKey: meQuery.queryKey })
      refresh()
    },
  })
  const disconnect = useMutation({
    mutationFn: async ({ id, keepEvents }: { id: string; keepEvents: boolean }) =>
      unwrap(
        await api.DELETE('/api/calendar/accounts/{account_id}', {
          params: { path: { account_id: id }, query: { keep_events: keepEvents } },
        }),
      ),
    onSuccess: refreshAll,
  })
  return { syncNow, pause, consent, setAccess, copyTarget, disconnect, reload: refresh }
}
