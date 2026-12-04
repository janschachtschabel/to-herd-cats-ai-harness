import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { pagedQuery } from '@/lib/paging'
import { calendarKeys } from '../keys'
import { useLoaded } from '../queries'

export type Feed = Schemas['FeedOut']
export type CreatedFeed = Schemas['FeedCreatedOut']

const feedsQuery = pagedQuery(calendarKeys.feeds, async (cursor) =>
  unwrap(await api.GET('/api/calendar/feeds', { params: { query: { cursor, limit: 100 } } })),
)

/** My feeds, newest first (revoked ones too, for a month). */
export function useFeeds({ enabled = true } = {}) {
  return useLoaded(feedsQuery, { enabled })
}

/** A new feed (`calendar.feed`; a person with TOTP names a current code). The answer
 *  holds the token this once: the caller shows it and lets it go, and the finished
 *  mutation is forgotten as soon as its form is gone (`gcTime: 0`, as for access
 *  tokens), so the token stays in no cache. */
export function useCreateFeed() {
  const queryClient = useQueryClient()
  return useMutation({
    gcTime: 0,
    mutationFn: async (body: Schemas['FeedIn']) =>
      unwrap(await api.POST('/api/calendar/feeds', { body })),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: calendarKeys.feeds }),
  })
}

/** Ends one of my feeds for good (idempotent). */
export function useRevokeFeed() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (feedId: string) =>
      unwrap(
        await api.DELETE('/api/calendar/feeds/{feed_id}', {
          params: { path: { feed_id: feedId } },
        }),
      ),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: calendarKeys.feeds }),
  })
}
