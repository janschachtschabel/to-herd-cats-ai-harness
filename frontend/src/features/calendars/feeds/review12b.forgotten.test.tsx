// Review of M10 task 12b (R12b-2): the feed's token is shown once, but the finished
// mutation keeps the API's answer (`state.data`) in TanStack's mutation cache for five
// minutes after „Fertig“ (the same finding as module review M8 2, G3, for access
// tokens: `useCreateToken` has `gcTime: 0`).
import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeFeed } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const SECRET = 'herd_cal_wegwerf-nur-im-test-000000000000000000'
const me = makeMe(['calendar.feed'], { id: 'user-me', time_zone: 'Europe/Berlin' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })

beforeEach(() => localStorage.clear())

test('after „Fertig“ the token is nowhere in the client’s memory', async () => {
  mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([makeCalendar({ id: 'cal-team', space_id: 'space-team' })]),
    'GET /api/calendar/events': page([]),
    'GET /api/calendar/overlays': page([]),
    'GET /api/auth/me/totp': { enabled_at: null, recovery_codes_left: 0, unavailable: null },
    'GET /api/calendar/feeds': page([]),
    'POST /api/calendar/feeds': { status: 201, body: { ...makeFeed(), secret: SECRET } },
  })
  const { user, queryClient } = await renderApp('/calendar?date=2026-11-19')
  await user.click(await screen.findByRole('button', { name: 'Kalender verwalten' }))
  await user.click(await screen.findByRole('menuitem', { name: 'Feeds …' }))
  const dialog = await screen.findByRole('dialog', { name: 'Feeds für andere Kalender-Apps' })
  await user.click(await within(dialog).findByRole('button', { name: 'Neuer Feed' }))
  await user.click(within(dialog).getByRole('button', { name: 'Feed anlegen' }))
  const secret = await within(dialog).findByRole('region', { name: 'Zugang zum neuen Feed' })
  await user.click(within(secret).getByRole('button', { name: 'Fertig' }))
  await waitFor(() => expect(within(dialog).queryByDisplayValue(SECRET)).toBeNull())
  const kept = queryClient
    .getMutationCache()
    .getAll()
    .map((m) => [m.state.data, m.state.variables])
  expect(JSON.stringify(kept)).not.toContain(SECRET)
  expect(
    JSON.stringify(
      queryClient
        .getQueryCache()
        .getAll()
        .map((q) => q.state.data),
    ),
  ).not.toContain(SECRET)
})
