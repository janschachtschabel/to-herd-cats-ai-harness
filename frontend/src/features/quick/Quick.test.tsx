import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { apiError, makeMe, makePage, makeSpace, mockApi, nodeOf, page } from '@/test/api'
import { makeCalendar } from '@/test/calendars'
import { renderApp } from '@/test/render'
import { noteOpened, recentOf } from './recent'

const space = makeSpace({ name: 'Handbuch', kind: 'team', my_role: 'editor' })
const other = makeSpace({ name: 'Archiv', kind: 'team', my_role: 'viewer' })
const urlaub = makePage({ space_id: space.id, title: 'Urlaub', path: 'urlaub' })
const me = makeMe(['directory.read', 'board.use'])
const ofPage = {
  kind: 'page',
  id: urlaub.id,
  title: 'Urlaub',
  number: null,
  space_id: space.id,
  space_name: space.name,
}
const ofTicket = {
  ...ofPage,
  kind: 'ticket',
  id: '00000000-0000-7000-8000-00000000aaaa',
  title: 'Drucker',
  number: 7,
}

function quickApi(more: Parameters<typeof mockApi>[0] = {}) {
  return mockApi({
    'GET /api/auth/me': me,
    'GET /api/spaces': page([space, other]),
    'GET /api/spaces/:id': space,
    'GET /api/spaces/:id/pages/tree': page([nodeOf(urlaub)]),
    'GET /api/spaces/:id/pages/by-path': urlaub,
    'GET /api/tags': page([]),
    'GET /api/pages/:id/attachments': page([]),
    'GET /api/pages/:id': urlaub,
    'GET /api/favorites': page([]),
    'GET /api/quick-access': [],
    ...more,
  })
}

/** The app's; a page's own head counts as one here too. */
const header = () => within(screen.getAllByRole('banner')[0]!)

describe('quick access', () => {
  beforeEach(() => localStorage.clear())

  test('the star keeps a page and lets it go again', async () => {
    let kept: object[] = []
    const calls = quickApi({
      'GET /api/favorites': () => page(kept),
      'PUT /api/favorites/:kind/:id': () => ((kept = [ofPage]), { status: 204 }),
      'DELETE /api/favorites/:kind/:id': () => ((kept = []), { status: 204 }),
    })
    const { user } = await renderApp(`/spaces/${space.id}/p/urlaub`)
    const star = await screen.findByRole('button', { name: 'Favorit' })
    expect(star).toHaveAttribute('aria-pressed', 'false')
    await user.click(star)
    await waitFor(() => expect(star).toHaveAttribute('aria-pressed', 'true'))
    expect(calls.find('PUT', `/api/favorites/page/${urlaub.id}`)).toHaveLength(1)
    await user.click(star)
    await waitFor(() => expect(star).toHaveAttribute('aria-pressed', 'false'))
    expect(calls.find('DELETE', `/api/favorites/page/${urlaub.id}`)).toHaveLength(1)
  })

  test('a full list is said in words', async () => {
    quickApi({ 'PUT /api/favorites/:kind/:id': apiError(409, 'favorites.limit') })
    const { user } = await renderApp(`/spaces/${space.id}/p/urlaub`)
    await user.click(await screen.findByRole('button', { name: 'Favorit' }))
    expect(await screen.findByText(/höchstens 100 Favoriten/)).toBeInTheDocument()
  })

  test('the header lists favourites and what was opened last, in that order', async () => {
    noteOpened(me.user.id, { kind: 'page', id: urlaub.id })
    noteOpened(me.user.id, { kind: 'ticket', id: ofTicket.id })
    const calls = quickApi({
      'GET /api/favorites': page([ofPage]),
      'GET /api/quick-access': [ofPage, ofTicket],
    })
    const { user } = await renderApp('/tickets')
    await user.click(header().getByRole('button', { name: 'Merkliste' }))
    const menu = await screen.findByRole('menu')
    const favorites = within(menu).getByRole('group', { name: 'Favoriten' })
    expect(within(favorites).getByRole('menuitem', { name: /Urlaub.*Handbuch/ })).toHaveAttribute(
      'href',
      `/go/page/${urlaub.id}?file=true`,
    )
    const recent = within(menu).getByRole('group', { name: 'Zuletzt geöffnet' })
    await waitFor(() => expect(within(recent).getAllByRole('menuitem')).toHaveLength(2))
    const [first] = within(recent).getAllByRole('menuitem')
    expect(first).toHaveTextContent('HC-7')
    expect(first).toHaveAttribute('href', '/tickets/7')
    const query = calls.find('GET', '/api/quick-access')[0]!.query
    expect(query.getAll('ticket')).toEqual([ofTicket.id])
    expect(query.getAll('page')).toEqual([urlaub.id])
  })

  test('an opened page is remembered, but not offered while one is on it', async () => {
    const calls = quickApi({ 'GET /api/quick-access': [ofPage] })
    const { user, router } = await renderApp(`/spaces/${space.id}/p/urlaub`)
    await screen.findByRole('button', { name: 'Favorit' })
    await user.click(header().getByRole('button', { name: 'Merkliste' }))
    expect(await screen.findByText(/Noch nichts geöffnet/)).toBeInTheDocument()
    expect(calls.find('GET', '/api/quick-access')).toHaveLength(0)
    await user.keyboard('{Escape}')
    await router.navigate({ to: '/tickets' })
    await user.click(header().getByRole('button', { name: 'Merkliste' }))
    expect(await screen.findByRole('menuitem', { name: /Urlaub/ })).toBeInTheDocument()
  })

  test('a page opened in an editor is remembered as well', async () => {
    quickApi()
    await renderApp(`/spaces/${space.id}/p/urlaub?view=edit`)
    await waitFor(() => expect(recentOf(me.user.id)).toEqual([{ kind: 'page', id: urlaub.id }]))
  })

  test('an empty search offers what was opened last, by keyboard too', async () => {
    noteOpened(me.user.id, { kind: 'page', id: urlaub.id })
    noteOpened(me.user.id, { kind: 'ticket', id: ofTicket.id })
    quickApi({ 'GET /api/quick-access': [ofPage, ofTicket] })
    const { user, router } = await renderApp('/spaces')
    await user.click(header().getByRole('button', { name: /Suche/ }))
    const list = await screen.findByRole('listbox', { name: 'Zuletzt geöffnet' })
    expect(within(list).getAllByRole('option')).toHaveLength(2)
    await user.keyboard('{ArrowDown}{Enter}')
    await waitFor(() => expect(router.state.location.pathname).toBe(`/spaces/${space.id}/p/urlaub`))
  })

  test('"Neu" makes a page in a space where one may, and opens it', async () => {
    const made = makePage({ space_id: space.id, title: 'Anreise', path: 'urlaub/anreise' })
    const calls = quickApi({
      'POST /api/spaces/:id/pages': { status: 201, body: made },
    })
    const { user, router } = await renderApp('/tickets')
    await user.click(header().getByRole('button', { name: 'Neu' }))
    await user.click(await screen.findByRole('menuitem', { name: 'Seite' }))
    const dialog = await screen.findByRole('dialog', { name: 'Neue Seite' })
    expect(within(dialog).queryByRole('option', { name: 'Archiv' })).toBeNull()
    await user.type(within(dialog).getByLabelText('Titel'), 'Anreise')
    await waitFor(() =>
      expect(within(dialog).getByRole('option', { name: /Urlaub/ })).toBeInTheDocument(),
    )
    await user.selectOptions(within(dialog).getByLabelText('Übergeordnete Seite'), urlaub.id)
    await user.click(within(dialog).getByRole('button', { name: 'Anlegen' }))
    await waitFor(() => expect(router.state.location.pathname).toMatch(/urlaub\/anreise$/))
    expect(calls.find('POST', `/api/spaces/${space.id}/pages`)[0]!.body).toMatchObject({
      title: 'Anreise',
      parent_id: urlaub.id,
    })
  })

  test('"Neu" offers only what one may make', async () => {
    mockApi({ 'GET /api/auth/me': makeMe([]), 'GET /api/spaces': page([other]) })
    await renderApp('/spaces')
    expect(header().queryByRole('button', { name: 'Neu' })).toBeNull()
  })

  test('"Neu" leads to a new event in the calendar', async () => {
    const calendar = makeCalendar({ space_id: space.id, name: 'Team' })
    quickApi({
      'GET /api/calendars': page([calendar]),
      'GET /api/calendar/events': page([]),
      'GET /api/calendar/proposals': page([]),
    })
    const { user, router } = await renderApp('/tickets')
    await user.click(header().getByRole('button', { name: 'Neu' }))
    await user.click(await screen.findByRole('menuitem', { name: 'Termin' }))
    expect(
      await screen.findByRole('dialog', { name: 'Neuer Termin' }, { timeout: 5000 }),
    ).toBeInTheDocument()
    expect(router.state.location.search).not.toHaveProperty('create')
  })
})
