import type { Permission } from '@/lib/api'
import { type Call, makeEntry, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'

/** A person in Berlin who may write to „Apfel“ and search the directory, with Ben
 *  (a person), Protokollant (an agent) to invite; `extra` adds or replaces routes. */
export function availabilityApi(
  extra: Record<string, unknown> = {},
  permissions: Permission[] = ['directory.read'],
) {
  const me = makeMe(permissions, { id: 'user-me', time_zone: 'Europe/Berlin' })
  const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
  const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })
  return mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([apfel]),
    'GET /api/calendar/events': page([]),
    'GET /api/calendar/overlays': page([]),
    'GET /api/directory': page([
      makeEntry({ id: 'user-ben', name: 'Ben Berg' }),
      makeEntry({ type: 'agent', id: 'agent-1', name: 'Protokollant' }),
    ]),
    'POST /api/calendars/:id/events': (call: Call, params: Record<string, string>) => ({
      status: 201,
      body: makeEvent({ id: 'new', calendar_id: params.id!, ...(call.body as object) }),
    }),
    ...extra,
  })
}
