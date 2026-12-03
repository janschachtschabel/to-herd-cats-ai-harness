import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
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
  const discover = useMutation({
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
 *  Google for the consent (the account waits until it comes back). */
export function useGoogleConnect() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (appId: string) => {
      const account = unwrap(
        await api.POST('/api/calendar/accounts', {
          body: { provider: 'google', oauth_client_id: appId },
        }),
      )
      void queryClient.invalidateQueries({ queryKey: calendarKeys.accounts })
      return authorize(account.id)
    },
    onSuccess: toConsent,
  })
}

/** What the person does with one of her accounts: sync now, her own pause (at its
 *  version), Google's consent again, a CalDAV account's new app password (at its
 *  version; forgotten once done) and disconnecting (its calendars kept as local ones or
 *  removed with their events). */
export function useAccountMutations() {
  const queryClient = useQueryClient()
  const refresh = () => void queryClient.invalidateQueries({ queryKey: calendarKeys.accounts })
  const refreshAll = () => void queryClient.invalidateQueries({ queryKey: calendarKeys.all })
  const path = (id: string) => ({ params: { path: { account_id: id } } })
  const syncNow = useMutation({
    mutationFn: async (id: string) =>
      unwrap(await api.POST('/api/calendar/accounts/{account_id}/sync', path(id))),
    onSuccess: refresh,
  })
  const pause = useMutation({
    mutationFn: async ({ account, paused }: { account: Account; paused: boolean }) =>
      unwrap(
        await api.PUT('/api/calendar/accounts/{account_id}', {
          ...path(account.id),
          body: { paused, version: account.version },
        }),
      ),
    onSuccess: refresh,
  })
  const consent = useMutation({ mutationFn: authorize, onSuccess: toConsent })
  const setAccess = useMutation({
    gcTime: 0,
    mutationFn: async ({ id, body }: { id: string; body: Schemas['AccessIn'] }) =>
      unwrap(await api.PUT('/api/calendar/accounts/{account_id}/access', { ...path(id), body })),
    onSuccess: refresh,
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
  return { syncNow, pause, consent, setAccess, disconnect }
}
