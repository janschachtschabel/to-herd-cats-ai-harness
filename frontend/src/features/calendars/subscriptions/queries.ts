import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { pagedQuery } from '@/lib/paging'
import { calendarKeys } from '../keys'
import { useLoaded } from '../queries'

export type Subscription = Schemas['SubscriptionOut']

/** A subscription the worker is about to fetch (due, not paused): its state is asked
 *  again every few seconds until the fetch is through. */
const POLL_MS = 5_000
/** The longest wait for one that comes due later (a timer's limit lies far above). */
const LONGEST_WAIT_MS = 60 * 60_000

/** When to ask the list again: every `POLL_MS` while one is due, else when the
 *  earliest one comes due (so polling starts with it while a dialog stays open),
 *  never while all are paused. */
export function pollDelay(subscriptions: Subscription[], now: number): number | false {
  const waits = subscriptions
    .filter((s) => s.paused_at === null)
    .map((s) => Date.parse(s.next_fetch_at) - now)
  if (waits.length === 0) return false
  return Math.min(Math.max(Math.min(...waits), POLL_MS), LONGEST_WAIT_MS)
}

const subscriptionsQuery = (spaceId: string) =>
  pagedQuery(calendarKeys.subscriptions(spaceId), async (cursor) =>
    unwrap(
      await api.GET('/api/spaces/{space_id}/calendar-subscriptions', {
        params: { path: { space_id: spaceId }, query: { cursor, limit: 100 } },
      }),
    ),
  )

/** The space's subscriptions (`calendar.moderate`), every page; asked again as
 *  `pollDelay` says. */
export function useSubscriptions(spaceId: string, { enabled = true } = {}) {
  return useLoaded(
    {
      ...subscriptionsQuery(spaceId),
      refetchInterval: (query) =>
        pollDelay(query.state.data?.pages.flatMap((page) => page.items) ?? [], Date.now()),
    },
    { enabled },
  )
}

/** A new subscription of a space (its calendar comes with it, so the calendar lists
 *  change too). */
export function useSubscribe() {
  const queryClient = useQueryClient()
  return useMutation({
    // The address may hold a secret: the finished mutation (its variables) is
    // forgotten as soon as its dialog is gone.
    gcTime: 0,
    mutationFn: async ({
      spaceId,
      body,
    }: {
      spaceId: string
      body: Schemas['SubscriptionCreate']
    }) =>
      unwrap(
        await api.POST('/api/spaces/{space_id}/calendar-subscriptions', {
          params: { path: { space_id: spaceId } },
          body,
        }),
      ),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: calendarKeys.all }),
  })
}

/** Changing (address, pause), fetching now and ending. Each names the version the
 *  list holds (409 `subscription.version_conflict` otherwise); ending archives the
 *  calendar, so the calendar lists change too. */
export function useSubscriptionMutations(spaceId: string) {
  const queryClient = useQueryClient()
  const refresh = () =>
    void queryClient.invalidateQueries({ queryKey: calendarKeys.subscriptions(spaceId) })
  const refreshAll = () => void queryClient.invalidateQueries({ queryKey: calendarKeys.all })
  const update = useMutation({
    gcTime: 0, // a new address may hold a secret
    mutationFn: async ({ id, body }: { id: string; body: Schemas['SubscriptionUpdate'] }) =>
      unwrap(
        await api.PATCH('/api/calendar-subscriptions/{subscription_id}', {
          params: { path: { subscription_id: id } },
          body,
        }),
      ),
    onSuccess: refresh,
  })
  const fetchNow = useMutation({
    mutationFn: async (id: string) =>
      unwrap(
        await api.POST('/api/calendar-subscriptions/{subscription_id}/fetch', {
          params: { path: { subscription_id: id } },
        }),
      ),
    onSuccess: refresh,
  })
  const remove = useMutation({
    mutationFn: async (subscription: Pick<Subscription, 'id' | 'version'>) =>
      unwrap(
        await api.DELETE('/api/calendar-subscriptions/{subscription_id}', {
          params: {
            path: { subscription_id: subscription.id },
            query: { version: subscription.version },
          },
        }),
      ),
    onSuccess: refreshAll,
  })
  return { update, fetchNow, remove, refresh }
}
