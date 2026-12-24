import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { pagedQuery, usePaged } from '@/lib/paging'

export type CalendarApp = Schemas['ClientOut']
export type AccountOverview = Schemas['AccountOverviewOut']

export const appsKey = ['admin', 'calendar', 'apps'] as const
const overviewKey = ['admin', 'calendar', 'accounts'] as const

const appsQuery = pagedQuery(appsKey, async (cursor) =>
  unwrap(
    await api.GET('/api/admin/calendar/oauth-clients', {
      params: { query: { cursor, limit: 100 } },
    }),
  ),
)

const overviewQuery = pagedQuery(overviewKey, async (cursor) =>
  unwrap(
    await api.GET('/api/admin/calendar/accounts', { params: { query: { cursor, limit: 50 } } }),
  ),
)

/** The administration's calendar page (`calendar.manage`): the calendar apps (Google's
 *  OAuth clients; their secret never comes back) and the organisation's accounts
 *  without content (person, provider, state, a code, counts). */
export function useAdminCalendar() {
  return { apps: usePaged(appsQuery), overview: usePaged(overviewQuery) }
}

/** A Google app from the template (name, client id and secret; the secret is
 *  forgotten once sent, `gcTime: 0`), changing one in place at its version (name,
 *  client id, a new secret; M10b-C-4) and removing one at its version (409
 *  `oauth_client.in_use` while an account uses it). `reload` reads the apps again. */
export function useCalendarAppMutations() {
  const queryClient = useQueryClient()
  const refresh = () => void queryClient.invalidateQueries({ queryKey: appsKey })
  const createGoogle = useMutation({
    gcTime: 0,
    mutationFn: async (body: Schemas['GooglePresetIn']) =>
      unwrap(await api.POST('/api/admin/calendar/oauth-clients/google', { body })),
    onSuccess: refresh,
  })
  const update = useMutation({
    gcTime: 0,
    mutationFn: async ({ id, body }: { id: string; body: Schemas['ClientUpdate'] }) =>
      unwrap(
        await api.PATCH('/api/admin/calendar/oauth-clients/{client_id}', {
          params: { path: { client_id: id } },
          body,
        }),
      ),
    onSuccess: refresh,
  })
  const remove = useMutation({
    mutationFn: async (app: Pick<CalendarApp, 'id' | 'version'>) =>
      unwrap(
        await api.DELETE('/api/admin/calendar/oauth-clients/{client_id}', {
          params: { path: { client_id: app.id }, query: { version: app.version } },
        }),
      ),
    // Any answer reads the apps again, so a stale version can go again (R17-2).
    onSettled: refresh,
  })
  return { createGoogle, update, remove, reload: refresh }
}
