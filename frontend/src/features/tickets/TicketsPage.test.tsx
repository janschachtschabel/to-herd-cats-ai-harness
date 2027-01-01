import { cleanup, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { type Call, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { makeSprint, makeTicket, makeTicketSummary } from '@/test/tickets'

const team = makeSpace({ id: 'space-1', name: 'Projekt Apfel', my_role: 'editor' })
const open = makeSpace({ id: 'space-2', name: 'Handbuch', my_role: 'viewer' })

function listApi(spaces = [team, open], extra = {}) {
  return mockApi({
    ...shellRoutes(makeMe([]), spaces),
    ...extra,
    'GET /api/tickets/counts': { assigned_open: 120 },
    'GET /api/tickets': (call: Call) =>
      call.query.get('assignee') === 'me'
        ? page([makeTicketSummary({ title: 'Meins', number: 1 })])
        : page([
            makeTicketSummary({ title: 'Meins', number: 1 }),
            makeTicketSummary({ title: 'Von Jan', number: 2, space_id: 'space-2' }),
          ]),
  })
}

describe('ticket list', () => {
  test('starts with my unfinished tickets; "all" and every filter go into the address', async () => {
    const api = listApi()
    const { router, user } = await renderApp('/tickets')
    expect(await screen.findByRole('link', { name: /HC-1\s*Meins/ })).toBeInTheDocument()
    const first = api.find('GET', '/api/tickets')[0]!
    expect(first.query.get('assignee')).toBe('me')
    expect(first.query.getAll('status_category')).toEqual(['open', 'active', 'review'])

    await user.click(screen.getByRole('button', { name: 'Alle Tickets' }))
    expect(await screen.findByRole('link', { name: /HC-2\s*Von Jan/ })).toBeInTheDocument()
    expect(router.state.location.search).toEqual({ who: 'all' })
    const rows = screen.getByRole('link', { name: /HC-2/ }).closest('li')!
    expect(within(rows).getByText('Handbuch')).toBeInTheDocument() // the space of a row

    await user.selectOptions(screen.getByRole('combobox', { name: 'Art' }), 'Fehler')
    await waitFor(() => expect(router.state.location.search).toEqual({ who: 'all', kind: 'bug' }))
    expect(api.find('GET', '/api/tickets').at(-1)!.query.get('kind')).toBe('bug')
    expect(api.find('GET', '/api/tickets').at(-1)!.query.get('assignee')).toBeNull()
  })

  test('the address restores the filters', async () => {
    const api = listApi()
    await renderApp('/tickets?who=all&state=done&space=space-1&q=Login')
    await screen.findByRole('link', { name: /HC-2/ })
    const asked = api.find('GET', '/api/tickets')[0]!
    expect(asked.query.getAll('status_category')).toEqual(['done'])
    expect(asked.query.get('q')).toBe('Login')
    // "space-1" is no id: dropped from the address, so it is not asked.
    expect(asked.query.get('space_id')).toBeNull()
  })

  test('one space chosen: its rows do not repeat its name', async () => {
    const id = '0190a000-0000-7000-8000-000000000002'
    listApi([makeSpace({ ...open, id })], {})
    await renderApp(`/tickets?who=all&space=${id}`)
    const row = (await screen.findByRole('link', { name: /HC-2/ })).closest('li')!
    expect(within(row).queryByText('Handbuch')).toBeNull()
  })

  test('filters that match nothing lead back to the whole list, the typed text too', async () => {
    mockApi({
      ...shellRoutes(makeMe([]), [team, open]),
      'GET /api/tickets/counts': { assigned_open: 0 },
      'GET /api/tickets': page([]),
    })
    const { router, user } = await renderApp('/tickets?who=all&kind=bug&q=Login')
    await user.click(await screen.findByRole('button', { name: 'Filter zurücksetzen' }))
    await waitFor(() => expect(router.state.location.search).toEqual({ who: 'all' }))
    expect(
      screen.getByRole('searchbox', { name: 'Titel oder Beschreibung durchsuchen' }),
    ).toHaveValue('')
  })

  test('the sidebar counts my unfinished tickets, capped at 99+', async () => {
    listApi()
    await renderApp('/tickets')
    const nav = screen.getByRole('navigation', { name: 'Hauptnavigation' })
    const work = within(nav.querySelector('[data-section="work"]') as HTMLElement)
    const link = await work.findByRole('link', { name: /Tickets/ })
    await waitFor(() => expect(link).toHaveTextContent('99+'))
    expect(link).toHaveTextContent('120 offene Tickets für dich')
  })

  test('new ticket: only with a space one may create in; opens the new ticket', async () => {
    const created = makeTicket({ number: 77, title: 'Neuer Fehler', kind: 'bug' })
    const api = listApi([team, open], {
      'POST /api/spaces/:id/tickets': { status: 201, body: created },
      'GET /api/tickets/:number': created,
      'GET /api/spaces/:id': team,
    })
    const { router, user } = await renderApp('/tickets')
    await user.click(await screen.findByRole('button', { name: 'Neues Ticket' }))
    const dialog = await screen.findByRole('dialog', { name: 'Neues Ticket' })
    // One space to create in (the viewer space is not offered): nothing to choose.
    expect(within(dialog).queryByRole('combobox', { name: 'Bereich' })).toBeNull()
    await user.type(within(dialog).getByRole('textbox', { name: 'Titel' }), 'Neuer Fehler')
    await user.selectOptions(within(dialog).getByRole('combobox', { name: 'Art' }), 'Fehler')
    await user.click(within(dialog).getByRole('button', { name: 'Anlegen' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/tickets/77'))
    const posted = api.find('POST', '/api/spaces/space-1/tickets')[0]!
    expect(posted.body).toMatchObject({ title: 'Neuer Fehler', kind: 'bug', priority: 'normal' })
  })

  test('no space to create in: no "new ticket"', async () => {
    listApi([open])
    await renderApp('/tickets')
    await screen.findByRole('link', { name: /HC-1/ })
    expect(screen.queryByRole('button', { name: 'Neues Ticket' })).toBeNull()
  })

  const OWN = '0190a000-0000-7000-8000-000000000001'
  const TEAM = '0190a000-0000-7000-8000-000000000002'
  const SALES = '0190a000-0000-7000-8000-000000000003'
  const three = [
    makeSpace({ id: OWN, name: 'Jan', kind: 'personal', my_role: 'admin' }),
    makeSpace({ id: TEAM, name: 'Projekt Apfel', my_role: 'editor' }),
    makeSpace({ id: SALES, name: 'Vertrieb', my_role: 'moderator' }),
  ]
  const making = {
    'POST /api/spaces/:id/tickets': { status: 201, body: makeTicket({ number: 77 }) },
    'GET /api/tickets/:number': makeTicket({ number: 77 }),
    'GET /api/spaces/:id': three[2],
  }
  const openDialog = async (path: string) => {
    const app = await renderApp(path)
    await app.user.click(await screen.findByRole('button', { name: 'Neues Ticket' }))
    return { ...app, dialog: within(await screen.findByRole('dialog')) }
  }

  test('a new ticket starts in the filtered space, else the last one used, else a shared one', async () => {
    localStorage.clear()
    listApi(three, making)
    const first = await openDialog(`/tickets?space=${SALES}`)
    expect(first.dialog.getByRole('combobox', { name: 'Bereich' })).toHaveValue(SALES)
    await first.user.type(first.dialog.getByRole('textbox', { name: 'Titel' }), 'Angebot')
    await first.user.click(first.dialog.getByRole('button', { name: 'Anlegen' }))
    await waitFor(() => expect(first.router.state.location.pathname).toBe('/tickets/77'))
    cleanup()
    const again = await openDialog('/tickets')
    expect(again.dialog.getByRole('combobox', { name: 'Bereich' })).toHaveValue(SALES)
    cleanup()
    localStorage.clear()
    const fresh = await openDialog('/tickets')
    expect(fresh.dialog.getByRole('combobox', { name: 'Bereich' })).toHaveValue(TEAM)
  })

  test('a new ticket takes person, sprint and parent; another space lets go of them', async () => {
    const me = makeMe(['directory.read'])
    const api = listApi(three, {
      'GET /api/auth/me': me,
      ...making,
      'GET /api/directory': page([{ type: 'user', id: 'lea', name: 'Lea Löwe' }]),
      'GET /api/spaces/:id/sprints': (call: Call) =>
        page(call.path.includes(SALES) ? [makeSprint({ id: 's-1', name: 'Messe' })] : []),
    })
    const { dialog, user } = await openDialog(`/tickets?space=${SALES}`)
    await user.click(dialog.getByRole('combobox', { name: 'Zugewiesen an' }))
    await user.click(await dialog.findByRole('option', { name: /Lea Löwe/ }))
    await dialog.findByRole('option', { name: 'Messe' })
    await user.selectOptions(dialog.getByRole('combobox', { name: 'Sprint' }), 'Messe')
    await user.type(dialog.getByRole('textbox', { name: 'Titel' }), 'Stand')
    await user.selectOptions(dialog.getByRole('combobox', { name: 'Bereich' }), TEAM)
    // An editor gives a ticket to nobody else, and this space has no sprint.
    expect(dialog.queryByRole('combobox', { name: 'Sprint' })).toBeNull()
    await user.selectOptions(dialog.getByRole('combobox', { name: 'Zugewiesen an' }), 'Mir')
    await user.selectOptions(dialog.getByRole('combobox', { name: 'Art' }), 'Epic')
    expect(dialog.queryByRole('combobox', { name: 'Übergeordnet' })).toBeNull()
    await user.click(dialog.getByRole('button', { name: 'Anlegen' }))
    await waitFor(() => expect(api.find('POST', `/api/spaces/${TEAM}/tickets`)).toHaveLength(1))
    expect(api.find('POST', `/api/spaces/${TEAM}/tickets`)[0]!.body).toMatchObject({
      assignee: { type: 'user', id: me.user.id },
      sprint_id: null,
      parent_id: null,
    })
  })
})
