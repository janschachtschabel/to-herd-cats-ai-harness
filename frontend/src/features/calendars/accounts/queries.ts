import {
  queryOptions,
  useInfiniteQuery,
  useMutation,
  useQueries,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'
import { useMemo } from 'react'
import { api, unwrap, type Page, type Schemas } from '@/lib/api'
import { pagedQuery } from '@/lib/paging'
import { calendarKeys, remoteKey } from '../keys'
import { retryCalendar } from '../queries'
import { pollDelay } from './state'

export type Account = Schemas['AccountOut']
export type Link = Schemas['LinkOut']
export type LinkMode = Schemas['LinkMode']
export type RemoteCalendar = Schemas['RemoteCalendarOut']
export type CalendarApp = Schemas['CalendarAppOut']

/** A short list read whole (at most five accounts a person, twenty calendars a
 *  personal space): every page, one after the other. */
async function everyPage<T>(fetchPage: (cursor?: string) => Promise<Page<T>>): Promise<T[]> {
  const items: T[] = []
  let cursor: string | undefined
  do {
    const page = await fetchPage(cursor)
    items.push(...page.items)
    cursor = page.next_cursor ?? undefined
  } while (cursor)
  return items
}

export const accountsQuery = queryOptions({
  queryKey: calendarKeys.accounts,
  queryFn: () =>
    everyPage(async (cursor) =>
      unwrap(
        await api.GET('/api/calendar/accounts', { params: { query: { cursor, limit: 100 } } }),
      ),
    ),
  retry: retryCalendar,
})

/** My accounts at calendar providers (also while syncing is off: they can still be let
 *  go). Asked again as `pollDelay` says, so a round's outcome shows. */
export function useAccounts({ enabled = true } = {}) {
  return useQuery({
    ...accountsQuery,
    enabled,
    refetchInterval: (query) => pollDelay(query.state.data ?? [], Date.now()),
  })
}

const linksQuery = (accountId: string) =>
  queryOptions({
    queryKey: calendarKeys.links(accountId),
    queryFn: () =>
      everyPage(async (cursor) =>
        unwrap(
          await api.GET('/api/calendar/accounts/{account_id}/links', {
            params: { path: { account_id: accountId }, query: { cursor, limit: 100 } },
          }),
        ),
      ),
    retry: retryCalendar,
  })

/** One account's links, asked again as the account is (`pollDelay`), so a round's
 *  outcome on its links shows. */
export function useLinks(account: Account) {
  return useQuery({
    ...linksQuery(account.id),
    refetchInterval: () => pollDelay([account], Date.now()),
  })
}

const NO_ACCOUNTS: Account[] = []

/** My link of a calendar and the account it belongs to (its state: syncing, paused,
 *  failing, to be connected again; M10b-C-9). */
export interface LinkedCalendar {
  link: Link
  account: Account | undefined
}

function byCalendar(results: { data?: Link[] | undefined }[]): ReadonlyMap<string, Link> {
  const links = new Map<string, Link>()
  for (const result of results)
    for (const link of result.data ?? []) links.set(link.calendar_id, link)
  return links
}

/** Every link of mine by its calendar's id, with its account: which of my `external`
 *  calendars are written here (`two_way`), how one is let go and whether its account
 *  syncs. Asked only while `enabled` (a listed calendar is external). */
export function useLinkedCalendars({ enabled = true } = {}): ReadonlyMap<string, LinkedCalendar> {
  const accounts = useQuery({ ...accountsQuery, enabled })
  const listed = (enabled && accounts.data) || NO_ACCOUNTS
  const links = useQueries({
    queries: listed.map((account) => linksQuery(account.id)),
    combine: byCalendar,
  })
  return useMemo(() => {
    const byId = new Map(listed.map((account) => [account.id, account]))
    const linked = new Map<string, LinkedCalendar>()
    for (const [calendarId, link] of links)
      linked.set(calendarId, { link, account: byId.get(link.account_id) })
    return linked
  }, [links, listed])
}

/** Whether I hold any calendar account (also one with no link, or while syncing is
 *  off for me), so the accounts page stays reachable to let it go (M10b-C-8). Asked
 *  only while `enabled`. */
export function useHasAccounts({ enabled = true } = {}): boolean {
  const accounts = useQuery({ ...accountsQuery, enabled })
  return enabled && (accounts.data?.length ?? 0) > 0
}

/** The account's calendars at its provider, asked now (and counted: 30 asks in 10
 *  minutes); never asked again by itself, forgotten once the picker closes. */
export function useRemoteCalendars(accountId: string, { enabled = true } = {}) {
  const query = useInfiniteQuery({
    ...pagedQuery(remoteKey(accountId), async (cursor) =>
      unwrap(
        await api.GET('/api/calendar/accounts/{account_id}/remote-calendars', {
          params: { path: { account_id: accountId }, query: { cursor, limit: 100 } },
        }),
      ),
    ),
    enabled,
    retry: false,
    gcTime: 0,
    staleTime: Infinity,
    refetchOnWindowFocus: false,
  })
  return {
    items: query.data?.pages.flatMap((page) => page.items) ?? [],
    isPending: query.isPending,
    isError: query.isError,
    error: query.error,
    refetch: () => void query.refetch(),
    hasMore: query.hasNextPage,
    loadingMore: query.isFetchingNextPage,
    loadMore: () => void query.fetchNextPage(),
  }
}

/** The organisation's calendar apps a Google account connects through. */
export function useCalendarApps({ enabled = true } = {}) {
  return useQuery({
    queryKey: calendarKeys.apps,
    queryFn: () =>
      everyPage(async (cursor) =>
        unwrap(await api.GET('/api/calendar/apps', { params: { query: { cursor, limit: 100 } } })),
      ),
    enabled,
    retry: retryCalendar,
  })
}

/** Linking a remote calendar (a new calendar in my personal space), a link's mode at
 *  its version (409 `calendar_sync.link_version_conflict`) and letting it go: every
 *  calendar query is stale afterwards (lists, windows, links). */
export function useLinkMutations() {
  const queryClient = useQueryClient()
  const refresh = () => void queryClient.invalidateQueries({ queryKey: calendarKeys.all })
  const link = useMutation({
    mutationFn: async ({ accountId, body }: { accountId: string; body: Schemas['LinkCreate'] }) =>
      unwrap(
        await api.POST('/api/calendar/accounts/{account_id}/links', {
          params: { path: { account_id: accountId } },
          body,
        }),
      ),
    onSuccess: refresh,
  })
  const setMode = useMutation({
    mutationFn: async ({ link, mode }: { link: Pick<Link, 'id' | 'version'>; mode: LinkMode }) =>
      unwrap(
        await api.PATCH('/api/calendar/links/{link_id}', {
          params: { path: { link_id: link.id } },
          body: { mode, version: link.version },
        }),
      ),
    onSuccess: refresh,
  })
  const unlink = useMutation({
    mutationFn: async ({ linkId, keepEvents }: { linkId: string; keepEvents: boolean }) =>
      unwrap(
        await api.DELETE('/api/calendar/links/{link_id}', {
          params: { path: { link_id: linkId }, query: { keep_events: keepEvents } },
        }),
      ),
    onSuccess: refresh,
  })
  return { link, setMode, unlink }
}
