import { act, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { meQuery } from '@/features/auth/queries'
import { ADMIN_PERMISSIONS, apiError, makeMe, mockApi, page } from '@/test/api'
import { makeConversation, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

// What the sidebar keeps showing while a group is folded, and where the focus goes.

const nav = () => screen.getByRole('navigation', { name: 'Hauptnavigation' })
const section = (id: string) => within(nav().querySelector<HTMLElement>(`[data-section="${id}"]`)!)
const heading = (name: string) => within(nav()).getByRole('button', { name })

const me = makeMe(['ai.use', 'directory.read'])
const admin = makeMe([...ADMIN_PERMISSIONS, 'tag.manage'])
const store = `herd.sidebar:${me.user.id}`

const dm = (name: string) => ({
  ...makeConversation({
    kind: 'dm',
    space_id: null,
    name: null,
    participants: [{ id: name, name, is_active: true }],
  }),
  last_message_at: null,
})
const unreadOf = (id: string) => ({ conversation_id: id, unread: 1, mentions: 0 })

describe('the sidebar in unusual states', () => {
  test('entering the administration from the keyboard keeps the focus in the page', async () => {
    mockApi(shellRoutes(admin))
    const { user, router } = await renderApp('/tickets')
    section('admin').getByRole('link', { name: 'Verwaltung' }).focus()
    await user.keyboard('{Enter}')
    await waitFor(() => expect(router.state.location.pathname).toBe('/admin'))
    await within(nav()).findByRole('link', { name: 'Zurück zur App' })
    expect(document.activeElement).not.toBe(document.body)
  })

  test('leaving the administration from the keyboard keeps the focus in the page', async () => {
    mockApi(shellRoutes(admin))
    const { user, router } = await renderApp('/admin')
    within(nav()).getByRole('link', { name: 'Zurück zur App' }).focus()
    await user.keyboard('{Enter}')
    await waitFor(() => expect(router.state.location.pathname).toBe('/spaces'))
    await within(nav()).findByRole('button', { name: 'Arbeit' })
    expect(document.activeElement).not.toBe(document.body)
  })

  test('a folded group hides no unread conversation without saying so', async () => {
    const dms = Array.from({ length: 9 }, (_, i) => dm(`Person ${i}`))
    mockApi({
      ...shellRoutes(me),
      'GET /api/dms': page(dms),
      'GET /api/conversations/unread': page(dms.map((d) => unreadOf(d.id))),
    })
    await renderApp('/spaces')
    await section('direct').findByRole('link', { name: /Person 0/ })
    const links = section('direct').queryAllByRole('link').length
    const more = section('direct').queryAllByRole('button', { name: /anzeigen|weitere/i }).length
    expect(links === 9 || more > 0).toBe(true)
  })

  test('a folded group says that something unread waits beyond the loaded page', async () => {
    localStorage.setItem(store, JSON.stringify({ choices: { channels: false } }))
    const loaded = makeConversation({ name: 'geladen' })
    const later = makeConversation({ name: 'spaeter' })
    mockApi({
      ...shellRoutes(me),
      'GET /api/channels': page([loaded], 'next'),
      'GET /api/conversations/unread': page([unreadOf(loaded.id), unreadOf(later.id)]),
    })
    await renderApp('/spaces')
    await section('channels').findByRole('link', { name: /geladen/ })
    expect(section('channels').queryByRole('button', { name: /Weitere/ })).not.toBeNull()
  })

  test('search and activity stay in place while the groups scroll', async () => {
    mockApi(shellRoutes(me))
    await renderApp('/spaces')
    for (const id of ['search', 'activity']) {
      const element = nav().querySelector(`[data-section="${id}"]`)!
      expect(element.closest('.overflow-y-auto')).toBeNull()
    }
  })

  test('opening the overview of all spaces unfolds the group it belongs to', async () => {
    localStorage.setItem(store, JSON.stringify({ groups: ['work', 'direct', 'agents'] }))
    mockApi(shellRoutes(me))
    await renderApp('/spaces')
    expect(heading('Bereiche')).toHaveAttribute('aria-expanded', 'true')
  })

  test('a folded group still says where one is on the overview of all spaces', async () => {
    localStorage.setItem(store, JSON.stringify({ choices: { spaces: false } }))
    mockApi(shellRoutes(me))
    await renderApp('/spaces')
    expect(section('spaces').queryByRole('link', { name: 'Alle Bereiche' })).not.toBeNull()
  })

  test('nothing is stored for nobody once the session ends', async () => {
    mockApi(shellRoutes(me))
    const { queryClient } = await renderApp('/tickets')
    act(() => {
      queryClient.setQueryData(meQuery.queryKey, null)
    })
    await waitFor(() => expect(queryClient.getQueryData(meQuery.queryKey)).toBeNull())
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0))
    })
    expect(localStorage.getItem('herd.sidebar:')).toBeNull()
  })

  test('the way back keeps the part of the page one came from', async () => {
    mockApi(shellRoutes(admin))
    const { user, router } = await renderApp('/tickets?status=open#teil')
    expect(router.state.location.hash).toBe('teil')
    await user.click(section('admin').getByRole('link', { name: 'Verwaltung' }))
    const back = await within(nav()).findByRole('link', { name: 'Zurück zur App' })
    expect(back.getAttribute('href')).toMatch(/#teil$/)
  })

  test('a folded group says that its list failed to load', async () => {
    localStorage.setItem(store, JSON.stringify({ choices: { direct: false } }))
    const lea = dm('Lea')
    mockApi({
      ...shellRoutes(me),
      'GET /api/dms': () => apiError(500, 'internal'),
      'GET /api/conversations/unread': page([unreadOf(lea.id)]),
    })
    await renderApp('/spaces')
    await waitFor(() => expect(heading('Direktnachrichten')).toBeInTheDocument())
    expect(await section('direct').findByText('Konnte nicht geladen werden.')).toBeInTheDocument()
  })

  test('localStorage that refuses leaves a working sidebar', async () => {
    const get = Storage.prototype.getItem
    const set = Storage.prototype.setItem
    const refuse = () => {
      throw new DOMException('refused', 'SecurityError')
    }
    Storage.prototype.getItem = refuse
    Storage.prototype.setItem = refuse
    try {
      mockApi(shellRoutes(me))
      const { user } = await renderApp('/tickets')
      await user.click(heading('Arbeit'))
      expect(heading('Arbeit')).toHaveAttribute('aria-expanded', 'false')
    } finally {
      Storage.prototype.getItem = get
      Storage.prototype.setItem = set
    }
  })

  test('another tab’s choice is not overwritten', async () => {
    mockApi(shellRoutes(me))
    const { user } = await renderApp('/spaces')
    localStorage.setItem(store, JSON.stringify({ choices: { agents: true } }))
    await user.click(heading('Arbeit'))
    expect(JSON.parse(localStorage.getItem(store)!).choices).toEqual({ agents: true, work: false })
  })

  test.each(['null', '[]', '7', '{"choices":null,"items":null,"groups":{}}'])(
    '%s in the store reads as nothing',
    async (stored) => {
      localStorage.setItem(store, stored)
      mockApi(shellRoutes(me))
      await renderApp('/spaces')
      expect(heading('Arbeit')).toHaveAttribute('aria-expanded', 'true')
    },
  )

  test('another person signing in gets her own sidebar', async () => {
    const other = makeMe(['ai.use'])
    localStorage.setItem(store, JSON.stringify({ choices: { work: false } }))
    mockApi(shellRoutes(me))
    const { queryClient } = await renderApp('/spaces')
    expect(heading('Arbeit')).toHaveAttribute('aria-expanded', 'false')
    mockApi(shellRoutes(other)) // the app asks once more who that is
    act(() => {
      queryClient.setQueryData(meQuery.queryKey, other)
    })
    await waitFor(() => expect(heading('Arbeit')).toHaveAttribute('aria-expanded', 'true'))
  })
})
