import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar } from '@/test/calendars'
import { makeAccount, makeLink } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

// R17-6: letting go removes what opened the dialog, so the focus goes to a heading.
const me = makeMe(['calendar.sync'], { id: 'user-me', time_zone: 'Europe/Berlin' })
const mine = makeSpace({
  id: 'space-me',
  name: 'Mia Muster',
  kind: 'personal',
  owner_user_id: 'user-me',
  my_role: 'admin',
})
const work = makeCalendar({
  id: 'cal-work',
  space_id: 'space-me',
  name: 'Arbeit',
  kind: 'external',
})

beforeEach(() => localStorage.clear())

function releaseApi() {
  let released = false
  let unlinked = false
  const api = mockApi({
    ...shellRoutes(me, [mine]),
    'GET /api/calendars': () => page(released || unlinked ? [] : [work]),
    'GET /api/calendar/accounts': () => page(released ? [] : [makeAccount({ id: 'acc-1' })]),
    'GET /api/calendar/accounts/:id/links': () =>
      page(
        released || unlinked
          ? []
          : [makeLink({ id: 'link-work', account_id: 'acc-1', calendar_id: 'cal-work' })],
      ),
    'GET /api/calendar/events': page([]),
    'GET /api/calendar/overlays': page([]),
    'DELETE /api/calendar/accounts/:id': () => {
      released = true
      return { status: 204 }
    },
    'DELETE /api/calendar/links/:id': () => {
      unlinked = true
      return { status: 204 }
    },
  })
  return api
}

describe('the focus after letting go', () => {
  test('a disconnected account leaves the focus on the page heading', async () => {
    releaseApi()
    const { user } = await renderApp('/calendar/accounts')
    const account = await screen.findByRole('region', { name: /dav\.example\.com/ })
    await user.click(within(account).getByRole('button', { name: 'Trennen …' }))
    const dialog = await screen.findByRole('dialog')
    await user.click(within(dialog).getByRole('button', { name: 'Trennen' }))
    await waitFor(() => expect(screen.queryByRole('region')).toBeNull())
    expect(document.activeElement).toBe(
      screen.getByRole('heading', { level: 1, name: 'Verbundene Kalender' }),
    )
  })

  test('an unlinked calendar leaves the focus on its account', async () => {
    releaseApi()
    const { user } = await renderApp('/calendar/accounts')
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    await user.click(within(row).getByRole('button', { name: 'Lösen …' }))
    const dialog = await screen.findByRole('dialog')
    await user.click(within(dialog).getByRole('button', { name: 'Lösen' }))
    await waitFor(() => expect(screen.queryByRole('listitem', { name: 'Arbeit' })).toBeNull())
    expect(document.activeElement).toBe(
      screen.getByRole('heading', { level: 2, name: /dav\.example\.com/ }),
    )
  })

  test('a calendar unlinked from its menu leaves the focus on the period', async () => {
    releaseApi()
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: 'Aktionen für Arbeit' }))
    await user.click(await screen.findByRole('menuitem', { name: 'Verknüpfung lösen …' }))
    const dialog = await screen.findByRole('dialog')
    await user.click(within(dialog).getByRole('radio', { name: /Termine entfernen/ }))
    await user.click(within(dialog).getByRole('button', { name: 'Lösen' }))
    await waitFor(() =>
      expect(screen.queryByRole('button', { name: 'Aktionen für Arbeit' })).toBeNull(),
    )
    expect(document.activeElement).toBe(screen.getByRole('heading', { level: 2, name: /2026/ }))
  })
})
