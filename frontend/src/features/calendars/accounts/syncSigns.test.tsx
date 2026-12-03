import { screen } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar } from '@/test/calendars'
import { makeAccount, makeLink } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { calendarAbilities } from '../abilities'

const me = makeMe(['calendar.sync'], { id: 'user-me', time_zone: 'Europe/Berlin' })
const mine = makeSpace({
  id: 'space-me',
  kind: 'personal',
  owner_user_id: 'user-me',
  my_role: 'admin',
})
const work = makeCalendar({ id: 'cal-ext', space_id: 'space-me', name: 'Arbeit', kind: 'external' })

beforeEach(() => localStorage.clear())

function linkedApi(
  account: Parameters<typeof makeAccount>[0],
  link: Parameters<typeof makeLink>[0] = {},
) {
  return mockApi({
    ...shellRoutes(me, [mine]),
    'GET /api/calendars': page([work]),
    'GET /api/calendar/events': page([]),
    'GET /api/calendar/overlays': page([]),
    'GET /api/calendar/accounts': page([makeAccount({ id: 'acc-1', ...account })]),
    'GET /api/calendar/accounts/:id/links': page([makeLink({ account_id: 'acc-1', ...link })]),
  })
}

/** Module review M10b, C-9: a linked calendar whose account does not sync says so in
 *  the list, as a way to the accounts page; new events stay allowed (they go out once
 *  it syncs again). */
describe('a linked calendar not being synced says so (M10b-C-9)', () => {
  test.each([
    [
      'paused by her',
      { state: 'paused', last_code: 'calendar_sync.paused_by_person' },
      'angehalten',
    ],
    ['paused for her', { state: 'paused', last_code: null }, 'angehalten'],
    ['failing', { state: 'failing', last_code: 'calendar_sync.timeout' }, 'Abgleich scheitert'],
    ['to be connected again', { state: 'needs_reconnect' }, 'neu verbinden'],
  ] as const)('%s', async (_name, account, word) => {
    linkedApi(account)
    await renderApp('/calendar?date=2026-11-19')
    const sign = await screen.findByRole('link', { name: new RegExp(`^${word}: Arbeit`) })
    expect(sign).toHaveTextContent(word)
    expect(sign).toHaveAttribute('href', '/calendar/accounts')
    expect(screen.getByRole('checkbox', { name: 'Arbeit verknüpft' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Neuer Termin' })).toBeInTheDocument()
  })

  test('a calendar that syncs shows no sign', async () => {
    linkedApi({ state: 'active' })
    await renderApp('/calendar?date=2026-11-19')
    await screen.findByRole('checkbox', { name: 'Arbeit verknüpft' })
    expect(screen.queryByRole('link', { name: /Arbeit wird nicht abgeglichen/ })).toBeNull()
  })
})

/** Module review M10b, A-5: a two-way link too large or gone at its provider is
 *  read-only here (409 `calendar.read_only`); the list says why and offers no new
 *  event into it. */
describe('a two-way link too large or gone is read-only (M10b-A-5)', () => {
  test.each([
    ['too_large', 'zu groß'],
    ['gone', 'dort weg'],
  ] as const)('%s', async (state, word) => {
    linkedApi({ state: 'active' }, { state })
    await renderApp('/calendar?date=2026-11-19')
    expect(
      await screen.findByRole('link', { name: new RegExp(`^${word}: Arbeit`) }),
    ).toBeInTheDocument()
    expect(screen.getByRole('checkbox', { name: 'Arbeit nur lesen' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Neuer Termin' })).toBeNull()
  })

  test('abilities follow the link state', () => {
    expect(calendarAbilities('admin', 'external', 'two_way', 'ok').write).toBe(true)
    expect(calendarAbilities('admin', 'external', 'two_way', 'too_large').write).toBe(false)
    expect(calendarAbilities('admin', 'external', 'two_way', 'gone').write).toBe(false)
  })
})

/** Module review M10b, C-8: with syncing off and no linked calendar listed, an
 *  account she still holds keeps the way to the accounts page open. */
describe('the accounts page stays reachable while she holds an account (M10b-C-8)', () => {
  const off = makeMe([], { id: 'user-me', time_zone: 'Europe/Berlin' })
  const local = makeCalendar({ id: 'cal-me', space_id: 'space-me', name: 'Privat' })

  function offApi(accounts: ReturnType<typeof makeAccount>[]) {
    return mockApi({
      ...shellRoutes(off, [{ ...mine, my_role: 'editor' }]),
      'GET /api/calendars': page([local]),
      'GET /api/calendar/events': page([]),
      'GET /api/calendar/overlays': page([]),
      'GET /api/calendar/accounts': page(accounts),
    })
  }

  test('an account with no link is reached from the calendar page', async () => {
    offApi([makeAccount({ id: 'acc-1', provider: 'google', state: 'needs_reconnect' })])
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: 'Kalender verwalten' }))
    expect(await screen.findByRole('menuitem', { name: /Verbundene Kalender/ })).toBeInTheDocument()
  })

  test('with no account and nothing else offered, there is no menu', async () => {
    offApi([])
    await renderApp('/calendar?date=2026-11-19')
    await screen.findByRole('checkbox', { name: 'Privat' })
    expect(screen.queryByRole('button', { name: 'Kalender verwalten' })).toBeNull()
  })
})
