// Review of M10 task 12b (R12b-3): a subscription's address may hold a secret and is
// "never shown after creation, only its host". The finished mutations keep it as
// their `variables` in TanStack's mutation cache for five minutes after the dialog
// closed (the connectors' secrets are forgotten at once: `FORGET_VARIABLES`).
import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeSubscription } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const me = makeMe([], { id: 'user-me', time_zone: 'Europe/Berlin' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'moderator' })
const holidays = makeCalendar({
  id: 'cal-sub',
  space_id: 'space-team',
  name: 'Feiertage',
  kind: 'subscription',
})
const TOKEN = 'geheim-7f3a'

beforeEach(() => localStorage.clear())

function kept(queryClient: Awaited<ReturnType<typeof renderApp>>['queryClient']): string {
  return JSON.stringify(
    queryClient
      .getMutationCache()
      .getAll()
      .map((m) => [m.state.data, m.state.variables]),
  )
}

test('once subscribed, the address is nowhere in the client’s memory', async () => {
  mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([holidays]),
    'GET /api/calendar/events': page([]),
    'GET /api/calendar/overlays': page([]),
    'POST /api/spaces/:id/calendar-subscriptions': {
      status: 201,
      body: makeSubscription({ calendar_id: 'cal-new', space_id: 'space-team' }),
    },
  })
  const { user, queryClient } = await renderApp('/calendar?date=2026-11-19')
  await user.click(await screen.findByRole('button', { name: 'Kalender verwalten' }))
  await user.click(await screen.findByRole('menuitem', { name: 'Kalender abonnieren …' }))
  const dialog = await screen.findByRole('dialog', { name: 'Kalender abonnieren' })
  await user.type(
    within(dialog).getByRole('textbox', { name: 'Adresse' }),
    `webcal://feiertage.example/${TOKEN}/de.ics`,
  )
  await user.type(within(dialog).getByRole('textbox', { name: 'Name' }), 'Feiertage')
  await user.click(within(dialog).getByRole('button', { name: 'Abonnieren' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(kept(queryClient)).not.toContain(TOKEN)
})

test('once the new address is saved and the dialog closed, it is forgotten too', async () => {
  const api = mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([holidays]),
    'GET /api/calendar/events': page([]),
    'GET /api/calendar/overlays': page([]),
    'GET /api/spaces/space-team/calendar-subscriptions': page([
      makeSubscription({ id: 'sub-1', calendar_id: 'cal-sub', version: 4 }),
    ]),
    'PATCH /api/calendar-subscriptions/sub-1': makeSubscription({ id: 'sub-1', version: 5 }),
  })
  const { user, queryClient } = await renderApp('/calendar?date=2026-11-19')
  await user.click(await screen.findByRole('button', { name: 'Aktionen für Feiertage' }))
  await user.click(await screen.findByRole('menuitem', { name: 'Abo verwalten …' }))
  const dialog = await screen.findByRole('dialog', { name: 'Abo „Feiertage“' })
  await user.click(await within(dialog).findByRole('button', { name: 'Adresse ändern' }))
  await user.type(
    within(dialog).getByRole('textbox', { name: 'Neue Adresse' }),
    `https://neu.example/${TOKEN}/a.ics`,
  )
  await user.click(within(dialog).getByRole('button', { name: 'Adresse speichern' }))
  await waitFor(() =>
    expect(api.find('PATCH', '/api/calendar-subscriptions/sub-1')).toHaveLength(1),
  )
  await waitFor(() =>
    expect(within(dialog).queryByRole('textbox', { name: 'Neue Adresse' })).toBeNull(),
  )
  await user.keyboard('{Escape}')
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(kept(queryClient)).not.toContain(TOKEN)
})
