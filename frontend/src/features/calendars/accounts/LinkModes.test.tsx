import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page, type Call } from '@/test/api'
import { makeCalendar } from '@/test/calendars'
import { makeAccount, makeLink, makeRemote } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { calendarAbilities } from '../abilities'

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
const family = makeCalendar({
  id: 'cal-family',
  space_id: 'space-me',
  name: 'Familie',
  kind: 'external',
})

beforeEach(() => localStorage.clear())

function linksApi(extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(me, [mine]),
    'GET /api/calendars': page([work, family]),
    'GET /api/calendar/accounts': page([makeAccount({ id: 'acc-1' })]),
    'GET /api/calendar/accounts/:id/links': page([
      makeLink({ id: 'link-work', account_id: 'acc-1', calendar_id: 'cal-work', version: 4 }),
    ]),
    'GET /api/calendar/events': page([]),
    'GET /api/calendar/overlays': page([]),
    ...extra,
  })
}

describe('choosing calendars and their modes', () => {
  test('the picker offers only what the provider allows and links in the chosen mode', async () => {
    const api = linksApi({
      'GET /api/calendar/accounts/:id/remote-calendars': page([
        makeRemote({ remote_id: 'work', name: 'Arbeit', link_id: 'link-work' }),
        makeRemote({ remote_id: 'holidays', name: 'Feiertage', writable: false }),
        makeRemote({ remote_id: 'private', name: 'Privat' }),
      ]),
      'POST /api/calendar/accounts/:id/links': {
        status: 201,
        body: makeLink({ id: 'link-new', remote_id: 'private', mode: 'busy_only' }),
      },
    })
    const { user } = await renderApp('/calendar/accounts')
    const account = await screen.findByRole('region', { name: /dav\.example\.com/ })
    await user.click(within(account).getByRole('button', { name: 'Kalender wählen …' }))
    const dialog = await screen.findByRole('dialog', { name: 'Kalender wählen' })
    expect(within(dialog).getByText(/liegen keine Inhalte hier/)).toBeInTheDocument()
    const linked = await within(dialog).findByRole('listitem', { name: 'Arbeit' })
    expect(within(linked).getByText('Verknüpft')).toBeInTheDocument()
    const holidays = within(dialog).getByRole('listitem', { name: 'Feiertage' })
    const holidayModes = within(holidays)
      .getAllByRole('option')
      .map((o) => o.textContent)
    expect(holidayModes).toEqual(['Nur lesen', 'Nur Verfügbarkeit (keine Inhalte)'])
    const privat = within(dialog).getByRole('listitem', { name: 'Privat' })
    await user.selectOptions(
      within(privat).getByRole('combobox', { name: 'Abgleich für Privat' }),
      'Nur Verfügbarkeit (keine Inhalte)',
    )
    await user.click(within(privat).getByRole('button', { name: 'Verknüpfen' }))
    await waitFor(() =>
      expect(api.find('POST', '/api/calendar/accounts/acc-1/links')[0]?.body).toEqual({
        remote_id: 'private',
        mode: 'busy_only',
      }),
    )
  })

  test('the remote calendars are asked again only when the picker opens', async () => {
    const api = linksApi({
      'GET /api/calendar/accounts/:id/remote-calendars': apiError(
        429,
        'calendar_sync.remote_limited',
      ),
    })
    const { user } = await renderApp('/calendar/accounts')
    const account = await screen.findByRole('region', { name: /dav\.example\.com/ })
    expect(api.find('GET', '/api/calendar/accounts/acc-1/remote-calendars')).toHaveLength(0)
    await user.click(within(account).getByRole('button', { name: 'Kalender wählen …' }))
    const dialog = await screen.findByRole('dialog', { name: 'Kalender wählen' })
    expect(
      await within(dialog).findByText(/Zu viele Anfragen an den Kalenderdienst/),
    ).toBeInTheDocument()
    expect(api.find('GET', '/api/calendar/accounts/acc-1/remote-calendars')).toHaveLength(1)
  })

  test('a mode change names the version; leaving two-way or to busy only it asks first', async () => {
    const api = linksApi({
      'PATCH /api/calendar/links/:id': (call: Call) => ({
        ...makeLink({ id: 'link-work', calendar_id: 'cal-work' }),
        mode: (call.body as { mode: string }).mode,
        version: 5,
      }),
    })
    const { user } = await renderApp('/calendar/accounts')
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    const mode = within(row).getByRole('combobox', { name: 'Abgleich für Arbeit' })
    expect(mode).toHaveValue('two_way')
    // CA2: what each mode does is read with the select.
    expect(mode).toHaveAccessibleDescription(/Nur Verfügbarkeit: nur belegte Zeiten/)
    await user.selectOptions(mode, 'read_only')
    const leaving = await screen.findByRole('alertdialog', { name: 'Nur noch lesen?' })
    expect(leaving).toHaveTextContent('nur noch beim Kalenderdienst')
    expect(leaving).toHaveTextContent('gehen verloren')
    expect(api.find('PATCH', '/api/calendar/links/link-work')).toHaveLength(0)
    await user.click(within(leaving).getByRole('button', { name: 'Umstellen' }))
    await waitFor(() =>
      expect(api.find('PATCH', '/api/calendar/links/link-work')[0]?.body).toEqual({
        mode: 'read_only',
        version: 4,
      }),
    )
    await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull())
    await user.selectOptions(mode, 'busy_only')
    const ask = await screen.findByRole('alertdialog', { name: 'Nur Verfügbarkeit abgleichen?' })
    expect(api.find('PATCH', '/api/calendar/links/link-work')).toHaveLength(1)
    await user.click(within(ask).getByRole('button', { name: 'Umstellen' }))
    await waitFor(() => expect(api.find('PATCH', '/api/calendar/links/link-work')).toHaveLength(2))
  })

  test('a stale version offers to reload', async () => {
    linksApi({
      'PATCH /api/calendar/links/:id': apiError(409, 'calendar_sync.link_version_conflict'),
    })
    const { user } = await renderApp('/calendar/accounts')
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    await user.selectOptions(
      within(row).getByRole('combobox', { name: 'Abgleich für Arbeit' }),
      'read_only',
    )
    const ask = await screen.findByRole('alertdialog', { name: 'Nur noch lesen?' })
    await user.click(within(ask).getByRole('button', { name: 'Umstellen' }))
    expect(
      await within(ask).findByRole('button', { name: 'Aktuelle Fassung laden' }),
    ).toBeInTheDocument()
  })

  test('unlinking asks whether the events stay', async () => {
    const api = linksApi({ 'DELETE /api/calendar/links/:id': { status: 204 } })
    const { user } = await renderApp('/calendar/accounts')
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    await user.click(within(row).getByRole('button', { name: 'Lösen …' }))
    const dialog = await screen.findByRole('dialog', { name: '„Arbeit“ lösen?' })
    await user.click(within(dialog).getByRole('button', { name: 'Lösen' }))
    await waitFor(() => expect(api.find('DELETE', '/api/calendar/links/link-work')).toHaveLength(1))
    expect(api.find('DELETE', '/api/calendar/links/link-work')[0]!.query.get('keep_events')).toBe(
      'true',
    )
  })
})

describe('linked calendars on the calendar page', () => {
  test('two-way is written here, the others are read only', () => {
    expect(calendarAbilities('admin', 'external', 'two_way').write).toBe(true)
    expect(calendarAbilities('admin', 'external', 'read_only').write).toBe(false)
    expect(calendarAbilities('admin', 'external').write).toBe(false)
    expect(calendarAbilities('viewer', 'external', 'two_way').write).toBe(false)
  })

  test('a linked calendar is unlinked from its menu, never archived', async () => {
    const api = linksApi({ 'DELETE /api/calendar/links/:id': { status: 204 } })
    const { user } = await renderApp('/calendar?date=2026-11-19')
    expect(await screen.findByText('verknüpft')).toBeInTheDocument()
    await user.click(await screen.findByRole('button', { name: 'Aktionen für Arbeit' }))
    expect(screen.queryByRole('menuitem', { name: 'Archivieren …' })).toBeNull()
    await user.click(await screen.findByRole('menuitem', { name: 'Verknüpfung lösen …' }))
    const dialog = await screen.findByRole('dialog', { name: '„Arbeit“ lösen?' })
    await user.click(within(dialog).getByRole('radio', { name: /Termine entfernen/ }))
    await user.click(within(dialog).getByRole('button', { name: 'Lösen' }))
    await waitFor(() =>
      expect(api.find('DELETE', '/api/calendar/links/link-work')[0]?.query.get('keep_events')).toBe(
        'false',
      ),
    )
  })

  test('the page leads to the connected calendars', async () => {
    linksApi()
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: 'Kalender verwalten' }))
    expect(await screen.findByRole('menuitem', { name: 'Verbundene Kalender …' })).toHaveAttribute(
      'href',
      '/calendar/accounts',
    )
  })
})
