// Review of 1.3.0, B-1: whatever ends the live document first (the socket's 4409 or a
// refetch of the page), what was written and not confirmed as stored is offered.
import { onlineManager } from '@tanstack/react-query'
import { act, fireEvent, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest'
import * as Y from 'yjs'
import type { SpaceRole } from '@/lib/api'
import { apiError, makePage } from '@/test/api'
import { renderApp } from '@/test/render'
import { fake, join, liveApi, space, typeInto } from './fakeLive.test-helper'

const { connections } = fake

vi.mock('./connect', async (original) => ({
  ...(await original<typeof import('./connect')>()),
  connectLive: (await import('./fakeLive.test-helper')).fakeConnectLive,
}))

beforeEach(() => fake.reset())
afterEach(() => onlineManager.setOnline(true))

const COPY = { name: 'Meinen Text als Markdown kopieren' }
const WORK = 'eine halbe Stunde Arbeit'
const BY_PATH = 'GET /api/spaces/:id/pages/by-path'

/** The live editor, joined, with its page and space as the server has them now. */
async function editing() {
  const server = {
    page: makePage({ space_id: space.id, content_md: 'Alter Text' }),
    path: null as null | (() => unknown),
    byId: null as null | (() => unknown),
    role: 'editor' as SpaceRole,
  }
  liveApi('editor', () => server.page, {
    [BY_PATH]: () => (server.path ? server.path() : server.page) as never,
    'GET /api/pages/:id': () => (server.byId ? server.byId() : server.page) as never,
    'GET /api/spaces/:id': () => ({ ...space, my_role: server.role }),
  })
  const app = await renderApp(`/spaces/${space.id}/p/handbuch?view=live`)
  // The first visit imports the editor (see `renderApp`).
  await waitFor(() => expect(connections).toHaveLength(1), { timeout: 4_000 })
  const first = connections[0]!
  join(first)
  const savedElsewhere = () => {
    server.page = { ...server.page, content_md: 'neu', collab_generation: 1, version: 2 }
  }
  return { ...app, server, first, savedElsewhere }
}

const later = () => act(() => new Promise((resolve) => setTimeout(resolve, 60)))
const refetchAll = (client: { invalidateQueries: () => Promise<void> }) =>
  act(() => client.invalidateQueries())

describe('text written while the connection was down', () => {
  test.each(['4409 first', 'refetch first'])('is offered once back online: %s', async (order) => {
    const { first, savedElsewhere } = await editing()
    act(() => onlineManager.setOnline(false))
    act(() => first.handlers.onConnected(false))
    typeInto(first.doc, WORK)
    savedElsewhere()
    if (order === '4409 first') act(() => first.handlers.onClose(4409))
    act(() => onlineManager.setOnline(true))
    await waitFor(() => expect(connections).toHaveLength(2))
    expect(first.destroyed).toBe(true)
    expect(await screen.findByRole('button', COPY)).toBeInTheDocument()
    expect(screen.getByText(/außerhalb der Live-Sitzung geändert/)).toBeInTheDocument()
  })

  test.each(['4409 first', 'refetch first'])(
    'is not claimed lost once stored: %s',
    async (order) => {
      const { first, savedElsewhere, queryClient } = await editing()
      typeInto(first.doc, WORK)
      act(() => first.handlers.onStored(Y.encodeSnapshot(Y.snapshot(first.doc))))
      savedElsewhere()
      if (order === '4409 first') act(() => first.handlers.onClose(4409))
      else await refetchAll(queryClient)
      await waitFor(() => expect(connections).toHaveLength(2))
      expect(await screen.findByText(/außerhalb der Live-Sitzung geändert/)).toBeInTheDocument()
      expect(screen.queryByRole('button', COPY)).toBeNull()
    },
  )

  test('stays offered when the page changes a second time, and what came after it too', async () => {
    const { first, server, savedElsewhere, queryClient, user } = await editing()
    typeInto(first.doc, WORK)
    savedElsewhere()
    await refetchAll(queryClient)
    await waitFor(() => expect(connections).toHaveLength(2))
    join(connections[1]!)
    typeInto(connections[1]!.doc, 'und noch ein Satz')
    server.page = { ...server.page, content_md: 'noch neuer', collab_generation: 2, version: 3 }
    await refetchAll(queryClient)
    await waitFor(() => expect(connections).toHaveLength(3))
    const write = vi.spyOn(navigator.clipboard, 'writeText').mockResolvedValue()
    await user.click(screen.getByRole('button', COPY))
    expect(write.mock.calls[0]![0]).toContain(WORK)
    expect(write.mock.calls[0]![0]).toContain('und noch ein Satz')
  })

  test('is asked about before leaving until it was copied', async () => {
    const { first, savedElsewhere, queryClient, router, user } = await editing()
    typeInto(first.doc, WORK)
    savedElsewhere()
    await refetchAll(queryClient)
    await waitFor(() => expect(connections).toHaveLength(2))
    join(connections[1]!)
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
    await user.click(screen.getByRole('button', { name: 'Fertig' }))
    await waitFor(() => expect(confirm).toHaveBeenCalledTimes(1))
    expect(confirm.mock.calls[0]![0]).toMatch(/Kopiere ihn vorher/)
    expect(router.state.location.search).toEqual({ view: 'live' })
    vi.spyOn(navigator.clipboard, 'writeText').mockResolvedValue()
    await user.click(screen.getByRole('button', COPY))
    await user.click(screen.getByRole('button', { name: 'Fertig' }))
    await waitFor(() => expect(router.state.location.search).toEqual({}))
    expect(confirm).toHaveBeenCalledTimes(1)
  })

  test('survives "Neu laden" after the session stopped', async () => {
    const { first, user } = await editing()
    typeInto(first.doc, WORK)
    act(() => first.handlers.onClose(4507))
    await user.click(await screen.findByRole('button', { name: 'Neu laden' }))
    await waitFor(() => expect(connections).toHaveLength(2))
    expect(screen.getByRole('button', COPY)).toBeInTheDocument()
  })
})

describe('a refetch never takes the open editor away', () => {
  test.each([
    ['the page is briefly not to be had', 503, 'server.error'],
    ['the page was moved or deleted', 404, 'page.not_found'],
  ])('%s', async (_name, status, code) => {
    const { first, server, queryClient } = await editing()
    typeInto(first.doc, WORK)
    server.path = () => apiError(status, code)
    await refetchAll(queryClient)
    await later()
    expect(first.destroyed).toBe(false)
    expect(screen.getByRole('textbox', { name: /Inhalt von/ })).toHaveTextContent(WORK)
  })

  test('the right to write was taken: the text stays, with why and the copy', async () => {
    const { first, server, queryClient } = await editing()
    typeInto(first.doc, WORK)
    server.role = 'viewer'
    await refetchAll(queryClient)
    await later()
    act(() => first.handlers.onClose(4403))
    expect(await screen.findByText(/Dir fehlt das Schreibrecht/)).toBeInTheDocument()
    expect(screen.getByRole('button', COPY)).toBeInTheDocument()
  })

  test('a moved page is followed to its new address and goes on live there', async () => {
    const { first, server, queryClient, router } = await editing()
    typeInto(first.doc, WORK)
    const old = 'handbuch'
    server.page = { ...server.page, path: 'team/handbuch', collab_generation: 1, version: 2 }
    server.path = () =>
      router.state.location.pathname.endsWith(`/p/${old}`)
        ? apiError(404, 'page.not_found')
        : server.page
    await refetchAll(queryClient)
    act(() => first.handlers.onClose(4409))
    await waitFor(() => expect(connections).toHaveLength(2))
    expect(router.state.location.pathname).toBe(`/spaces/${space.id}/p/team/handbuch`)
    expect(router.state.location.search).toEqual({ view: 'live' })
    expect(await screen.findByRole('button', COPY)).toBeInTheDocument()
  })
  test.each(['live', 'edit'])('another page made at its address meanwhile: %s', async (view) => {
    const other = { ...makePage({ title: 'Andere', space_id: space.id }), id: crypto.randomUUID() }
    const { first, server, queryClient, router } = await editing()
    if (view === 'edit') {
      await act(() => router.navigate({ to: '.', search: { view: 'edit' } as never }))
      const area = await screen.findByRole('textbox', { name: 'Markdown' }, { timeout: 4_000 })
      fireEvent.change(area, { target: { value: WORK } })
      server.path = () => other
      await refetchAll(queryClient)
      await later()
      expect(screen.getByRole('textbox', { name: 'Markdown' })).toHaveValue(WORK)
      return
    }
    typeInto(first.doc, WORK)
    server.path = () => other
    await refetchAll(queryClient)
    await later()
    expect(connections).toHaveLength(1)
    expect(screen.getByRole('textbox', { name: /Inhalt von/ })).toHaveTextContent(WORK)
    act(() => first.handlers.onClose(4404)) // the socket tells: this page is gone
    expect(await screen.findByRole('button', COPY)).toBeInTheDocument()
    // Who goes to the address again reads what is there now.
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    await act(() => router.navigate({ to: '.', search: {} }))
    expect(await screen.findByRole('heading', { name: 'Andere' })).toBeInTheDocument()
  })

  test('who has left is not taken along to where the page was moved', async () => {
    const { first, server, router } = await editing()
    let answer = () => {}
    server.byId = () => new Promise((resolve) => (answer = () => resolve(server.page)))
    act(() => first.handlers.onClose(4409))
    await act(() => router.navigate({ to: '/spaces' }))
    server.page = { ...server.page, path: 'team/handbuch', collab_generation: 1, version: 2 }
    await act(async () => answer())
    await later()
    expect(router.state.location.pathname).toBe('/spaces')
  })
})
