import { screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest'
import type { Board } from '@/lib/api'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { makeTicket, makeTicketSummary, STATUSES, statusRef } from '@/test/tickets'

const first = makeTicketSummary({ number: 42, version: 3 })
const second = makeTicketSummary({ number: 43, title: 'Export bricht ab' })

const boardOf = (ordered = false, items = [first, second]): Board => ({
  columns: STATUSES.map((status, at) => ({
    status: statusRef(status),
    count: at ? 0 : items.length,
    items: at ? [] : items,
    next_cursor: null,
    ordered: at === 0 && ordered,
  })),
})

function api(extra = {}, board: () => Board = () => boardOf()) {
  const space = makeSpace({ id: 'space-1', name: 'Projekt Apfel', my_role: 'editor' })
  return mockApi({
    ...shellRoutes(makeMe([]), [space]),
    'GET /api/spaces/:id': space,
    'GET /api/spaces/:id/pages/tree': page([]),
    'GET /api/tags': page([]),
    'GET /api/spaces/:id/epics': page([]),
    'GET /api/spaces/:id/statuses': page(STATUSES),
    'GET /api/spaces/:id/board': () => board(),
    'GET /api/tickets/42': makeTicket(first),
    'GET /api/tickets/43': makeTicket(second),
    ...extra,
  })
}

function wide(matches: boolean) {
  vi.stubGlobal('matchMedia', (query: string) => ({
    matches: matches && query.includes('1280px'),
    media: query,
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
    addListener: () => undefined,
    removeListener: () => undefined,
  }))
}

describe('a ticket beside the board', () => {
  beforeEach(() => wide(true))
  afterEach(() => vi.unstubAllGlobals())

  test('a click opens it there, closing it gives the focus back to its card', async () => {
    api()
    const { router, user } = await renderApp('/spaces/space-1/board?kind=bug')
    await user.click(await screen.findByRole('link', { name: /HC-42/ }))
    const panel = await screen.findByRole('complementary', { name: 'Ticket HC-42' })
    expect(router.state.location.search).toEqual({ kind: 'bug', ticket: 42 })
    expect(
      await within(panel).findByRole('heading', { level: 2, name: first.title }),
    ).toBeInTheDocument()
    expect(panel).toHaveFocus()
    expect(screen.getByRole('link', { name: /HC-43/ })).toBeVisible()
    expect(within(panel).getByRole('link', { name: 'Ganze Seite' })).toHaveAttribute(
      'href',
      '/tickets/42',
    )
    await user.click(within(panel).getByRole('button', { name: 'HC-42 schließen' }))
    await waitFor(() => expect(router.state.location.search).toEqual({ kind: 'bug' }))
    expect(screen.queryByRole('complementary', { name: 'Ticket HC-42' })).toBeNull()
    await waitFor(() => expect(screen.getByRole('link', { name: /HC-42/ })).toHaveFocus())
  })

  test('Back closes the ticket, however many were looked at', async () => {
    api()
    const { router, user } = await renderApp('/spaces/space-1/board')
    await user.click(await screen.findByRole('link', { name: /HC-42/ }))
    await screen.findByRole('complementary', { name: 'Ticket HC-42' })
    await user.click(screen.getByRole('link', { name: /HC-43/ }))
    await screen.findByRole('complementary', { name: 'Ticket HC-43' })
    router.history.back()
    await waitFor(() => expect(router.state.location.search).toEqual({}))
    expect(router.state.location.pathname).toBe('/spaces/space-1/board')
  })

  test("in a narrow window a click leads to the ticket's page", async () => {
    wide(false)
    api()
    const { router, user } = await renderApp('/spaces/space-1/board')
    await user.click(await screen.findByRole('link', { name: /HC-42/ }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/tickets/42'))
  })

  test('a title begun is not lost without a question; a filter asks nothing', async () => {
    const asked = vi.spyOn(window, 'confirm').mockReturnValue(false)
    api()
    const { router, user } = await renderApp('/spaces/space-1/board?ticket=42')
    const panel = await screen.findByRole('complementary', { name: 'Ticket HC-42' })
    await user.click(await within(panel).findByRole('button', { name: 'Titel ändern' }))
    await user.type(within(panel).getByRole('textbox', { name: 'Titel' }), ' immer')
    await user.type(screen.getByRole('searchbox', { name: 'Tickets im Board suchen' }), 'x')
    await waitFor(() => expect(router.state.location.search).toMatchObject({ q: 'x' }))
    expect(asked).not.toHaveBeenCalled()
    await user.click(await screen.findByRole('link', { name: /HC-43/ }))
    await waitFor(() => expect(asked).toHaveBeenCalledOnce())
    expect(router.state.location.search).toMatchObject({ ticket: 42 })
    expect(within(panel).getByRole('textbox', { name: 'Titel' })).toHaveValue(
      `${first.title} immer`,
    )
    asked.mockRestore()
  })
})

describe('ordering a column by hand', () => {
  test('the menu moves a card past its neighbour', async () => {
    let placed = false
    const calls = api(
      {
        'POST /api/tickets/:number/place': () => {
          placed = true
          return makeTicket(first)
        },
      },
      () => (placed ? boardOf(true, [second, first]) : boardOf()),
    )
    const { user } = await renderApp('/spaces/space-1/board')
    await user.click(await screen.findByRole('button', { name: 'Weitere Aktionen für HC-42' }))
    expect(await screen.findByRole('menuitem', { name: 'Nach oben' })).toHaveAttribute(
      'aria-disabled',
      'true',
    )
    await user.click(screen.getByRole('menuitem', { name: 'Nach unten' }))
    await waitFor(() =>
      expect(screen.getAllByRole('article').map((card) => card.textContent)).toEqual([
        expect.stringContaining('HC-43'),
        expect.stringContaining('HC-42'),
      ]),
    )
    expect(calls.find('POST', '/api/tickets/42/place')[0]!.body).toEqual({
      status_id: STATUSES[0]!.id,
      next_to: second.id,
      side: 'after',
      version: 3,
    })
    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'Weitere Aktionen für HC-42' })).toHaveFocus(),
    )
  })

  test('a column ordered by hand goes back to the order by urgency, after a question', async () => {
    let ordered = true
    const calls = api(
      {
        'DELETE /api/spaces/:id/board/:status/order': () => {
          ordered = false
          return { status: 204 }
        },
      },
      () => boardOf(ordered),
    )
    const { user } = await renderApp('/spaces/space-1/board')
    const menu = { name: 'Weitere Aktionen für Spalte Neu' }
    await user.click(await screen.findByRole('button', menu))
    await user.click(await screen.findByRole('menuitem', { name: 'Nach Dringlichkeit ordnen …' }))
    const dialog = await screen.findByRole('alertdialog')
    expect(dialog).toHaveTextContent('geht für alle verloren')
    await user.click(within(dialog).getByRole('button', { name: 'Ordnen' }))
    await waitFor(() => expect(screen.queryByRole('button', menu)).toBeNull())
    expect(calls.find('DELETE', `/api/spaces/space-1/board/${STATUSES[0]!.id}/order`)).toHaveLength(
      1,
    )
  })
})
