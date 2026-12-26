import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page, type Call } from '@/test/api'
import { makeCalendar } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const me = makeMe([], { id: 'user-me', time_zone: 'Europe/Berlin' })
const mine = makeSpace({
  id: 'space-me',
  name: 'Mia Muster',
  kind: 'personal',
  owner_user_id: 'user-me',
  my_role: 'admin',
})
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'moderator' })
const open = makeSpace({ id: 'space-open', name: 'Handbuch', kind: 'open', my_role: 'editor' })
const own = makeCalendar({ id: 'cal-me', space_id: 'space-me', name: null, is_default: true })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })
const manual = makeCalendar({ id: 'cal-open', space_id: 'space-open', name: 'Termine' })

beforeEach(() => localStorage.clear())

function manageApi(extra: Record<string, unknown> = {}, spaces = [mine, team, open]) {
  return mockApi({
    ...shellRoutes(me, spaces),
    'GET /api/calendars': page([own, apfel, manual]),
    'GET /api/calendar/events': page([]),
    'GET /api/calendar/overlays': page([]),
    ...extra,
  })
}

async function rowAction(name: string, action: string) {
  const view = await renderApp('/calendar?date=2026-11-19')
  await view.user.click(await screen.findByRole('button', { name: `Aktionen für ${name}` }))
  await view.user.click(await screen.findByRole('menuitem', { name: action }))
  return view
}

describe('making a calendar', () => {
  test('in a space one moderates: name, tone and zone', async () => {
    const api = manageApi({
      'POST /api/spaces/:id/calendars': {
        status: 201,
        body: makeCalendar({ space_id: 'space-team', name: 'Urlaub' }),
      },
    })
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: 'Kalender verwalten' }))
    await user.click(await screen.findByRole('menuitem', { name: 'Neuer Kalender …' }))
    const dialog = await screen.findByRole('dialog', { name: 'Neuer Kalender' })
    const space = within(dialog).getByRole('combobox', { name: 'Bereich' })
    const offered = within(space)
      .getAllByRole('option')
      .map((option) => option.textContent)
    expect(offered).toEqual(['Mein Bereich', 'Projekt Apfel'])
    await user.selectOptions(space, 'Projekt Apfel')
    await user.type(within(dialog).getByRole('textbox', { name: 'Name' }), '  Urlaub ')
    await user.click(within(dialog).getByRole('radio', { name: 'Grün' }))
    await user.selectOptions(
      within(dialog).getByRole('combobox', { name: 'Zeitzone' }),
      'Europe/London',
    )
    const before = api.find('GET', '/api/calendars').length
    await user.click(within(dialog).getByRole('button', { name: 'Kalender anlegen' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.find('POST', '/api/spaces/space-team/calendars')[0]!.body).toEqual({
      name: 'Urlaub',
      color: 'green',
      time_zone: 'Europe/London',
    })
    await waitFor(() => expect(api.find('GET', '/api/calendars').length).toBeGreaterThan(before))
  })

  test('the twentieth is the last: the limit is worded', async () => {
    manageApi({ 'POST /api/spaces/:id/calendars': apiError(409, 'calendar.limit') })
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: 'Kalender verwalten' }))
    await user.click(await screen.findByRole('menuitem', { name: 'Neuer Kalender …' }))
    const dialog = await screen.findByRole('dialog', { name: 'Neuer Kalender' })
    await user.type(within(dialog).getByRole('textbox', { name: 'Name' }), 'Noch einer')
    await user.click(within(dialog).getByRole('button', { name: 'Kalender anlegen' }))
    expect(
      await within(dialog).findByText('Ein Bereich hat höchstens 20 Kalender.'),
    ).toBeInTheDocument()
  })

  test('without moderate anywhere nothing is offered', async () => {
    manageApi({}, [open])
    await renderApp('/calendar?date=2026-11-19')
    await screen.findByRole('button', { name: 'Aktionen für Termine' })
    expect(screen.queryByRole('button', { name: 'Kalender verwalten' })).toBeNull()
  })
})

describe('changing a calendar', () => {
  test('sends only what changed, at the version it read', async () => {
    const api = manageApi({ 'PATCH /api/calendars/cal-team': { ...apfel, name: 'Birne' } })
    const { user } = await rowAction('Apfel', 'Bearbeiten …')
    const dialog = await screen.findByRole('dialog', { name: 'Kalender „Apfel“ bearbeiten' })
    const name = within(dialog).getByRole('textbox', { name: 'Name' })
    await user.clear(name)
    await user.type(name, 'Birne')
    await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.find('PATCH', '/api/calendars/cal-team')[0]!.body).toEqual({
      name: 'Birne',
      version: 1,
    })
  })

  test('a 409 loads the current version; one’s input stays and goes at it', async () => {
    let version = 1
    const api = manageApi({
      'GET /api/calendars': () =>
        page([
          own,
          makeCalendar({ ...apfel, version, color: version > 1 ? 'red' : 'blue' }),
          manual,
        ]),
      'PATCH /api/calendars/cal-team': (call: Call) =>
        (call.body as { version: number }).version === 1
          ? apiError(409, 'calendar.version_conflict', 'stale', { current_version: 2 })
          : { ...apfel, name: 'Birne', version: 3 },
    })
    const { user } = await rowAction('Apfel', 'Bearbeiten …')
    const dialog = await screen.findByRole('dialog', { name: 'Kalender „Apfel“ bearbeiten' })
    const name = within(dialog).getByRole('textbox', { name: 'Name' })
    await user.clear(name)
    await user.type(name, 'Birne')
    version = 2
    await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
    await user.click(await within(dialog).findByRole('button', { name: 'Aktuelle Fassung laden' }))
    await waitFor(() =>
      expect(within(dialog).queryByRole('button', { name: 'Aktuelle Fassung laden' })).toBeNull(),
    )
    expect(name).toHaveValue('Birne')
    // The form names what someone else changed; it still shows what one typed.
    expect(within(dialog).getByRole('status')).toHaveTextContent(
      'Inzwischen hat jemand anderes geändert: Farbe.',
    )
    await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(api.find('PATCH', '/api/calendars/cal-team')).toHaveLength(2))
    // The tone someone else set meanwhile is not sent back over.
    expect(api.find('PATCH', '/api/calendars/cal-team')[1]!.body).toEqual({
      name: 'Birne',
      version: 2,
    })
  })

  test('a renamed default cannot lose its name: refused in words, nothing sent', async () => {
    const renamed = makeCalendar({ ...own, name: 'Privat' })
    const api = manageApi({ 'GET /api/calendars': page([renamed, apfel, manual]) })
    const { user } = await rowAction('Privat', 'Bearbeiten …')
    const dialog = await screen.findByRole('dialog', { name: 'Kalender „Privat“ bearbeiten' })
    await user.clear(within(dialog).getByRole('textbox', { name: 'Name' }))
    await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
    expect(
      await within(dialog).findByText(/Ein Standardkalender, der einmal einen Namen bekommen hat/),
    ).toBeInTheDocument()
    expect(screen.getByRole('dialog', { name: 'Kalender „Privat“ bearbeiten' })).toBeVisible()
    expect(api.find('PATCH', '/api/calendars/cal-me')).toHaveLength(0)
  })

  test('archiving asks first and names the version; a default offers no archiving', async () => {
    const api = manageApi({ 'DELETE /api/calendars/cal-team': { status: 204 } })
    const { user } = await rowAction('Apfel', 'Archivieren …')
    const dialog = await screen.findByRole('alertdialog', { name: 'Kalender „Apfel“ archivieren?' })
    // its events go for everyone, the invited too (review M10c-C-2/C-3)
    expect(
      within(dialog).getByText(/Termine werden für alle gelöscht, auch für eingeladene Personen/),
    ).toBeInTheDocument()
    await user.click(within(dialog).getByRole('button', { name: 'Archivieren' }))
    await waitFor(() => expect(api.find('DELETE', '/api/calendars/cal-team')).toHaveLength(1))
    expect(api.find('DELETE', '/api/calendars/cal-team')[0]!.query.get('version')).toBe('1')
    await user.click(screen.getByRole('button', { name: 'Aktionen für Mein Kalender' }))
    const menu = await screen.findByRole('menu')
    expect(within(menu).getByRole('menuitem', { name: 'Bearbeiten …' })).toBeInTheDocument()
    expect(within(menu).queryByRole('menuitem', { name: 'Archivieren …' })).toBeNull()
  })

  test('only with moderate', async () => {
    manageApi()
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: 'Aktionen für Termine' }))
    const menu = await screen.findByRole('menu')
    expect(within(menu).queryByRole('menuitem', { name: 'Bearbeiten …' })).toBeNull()
    expect(within(menu).queryByRole('menuitem', { name: 'Archivieren …' })).toBeNull()
  })
})
