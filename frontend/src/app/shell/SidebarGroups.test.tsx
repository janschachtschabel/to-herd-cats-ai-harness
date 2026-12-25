import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { ADMIN_PERMISSIONS, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeConversation, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const nav = () => screen.getByRole('navigation', { name: 'Hauptnavigation' })
const section = (id: string) => within(nav().querySelector(`[data-section="${id}"]`)!)
const heading = (name: string) => within(nav()).getByRole('button', { name })
const open = (name: string) => heading(name).getAttribute('aria-expanded') === 'true'
const linksOf = (id: string) =>
  section(id)
    .queryAllByRole('link')
    .map((link) => link.textContent)

const me = makeMe(['ai.use', 'directory.read'])
const store = `herd.sidebar:${me.user.id}`

function dm(name: string) {
  return {
    ...makeConversation({
      kind: 'dm',
      space_id: null,
      name: null,
      participants: [{ id: name, name, is_active: true }],
    }),
    last_message_at: null,
  }
}

describe('sidebar groups', () => {
  test('daily work stands first, and the first three groups are open for a new person', async () => {
    mockApi(shellRoutes(me))
    await renderApp('/spaces')
    const order = [...nav().querySelectorAll('[data-section]')].map((s) =>
      s.getAttribute('data-section'),
    )
    expect(order).toEqual(['search', 'activity', 'work', 'spaces', 'channels', 'direct', 'agents'])
    expect(['Arbeit', 'Bereiche', 'Kanäle', 'Direktnachrichten', 'KI-Agenten'].map(open)).toEqual([
      true,
      true,
      true,
      false,
      false,
    ])
    expect(linksOf('agents')).toEqual([])
  })

  test('a heading folds its group, and the choice outlives a reload', async () => {
    mockApi(shellRoutes(me))
    const { user } = await renderApp('/spaces')
    expect(section('work').getByRole('link', { name: 'Mein Board' })).toBeInTheDocument()
    await user.click(heading('Arbeit'))
    expect(open('Arbeit')).toBe(false)
    expect(linksOf('work')).toEqual([])
    await user.click(heading('KI-Agenten'))
    expect(section('agents').getByRole('link', { name: 'Meine Läufe' })).toBeInTheDocument()

    document.body.innerHTML = ''
    await renderApp('/spaces')
    expect(open('Arbeit')).toBe(false)
    expect(open('KI-Agenten')).toBe(true)
  })

  test('spaces stand under their team, my own first and those of no team last', async () => {
    const team = (name: string) => ({ id: `team-${name}`, name })
    mockApi(
      shellRoutes(me, [
        makeSpace({ kind: 'open', name: 'Allgemein' }),
        makeSpace({ name: 'Verkauf', team: team('Vertrieb') }),
        makeSpace({ name: 'Angebote', team: team('Vertrieb') }),
        makeSpace({ name: 'Technik', team: team('Entwicklung') }),
        makeSpace({ kind: 'personal', name: me.user.name, owner_user_id: me.user.id }),
      ]),
    )
    await renderApp('/activity')
    await section('spaces').findByRole('link', { name: 'Technik' })
    const list = nav().querySelector('[data-section="spaces"]')!
    expect(
      [...list.querySelectorAll('h3, li')].map((e) => `${e.tagName} ${e.textContent}`),
    ).toEqual([
      'LI Mein Bereich',
      'H3 Entwicklung',
      'LI Technik',
      'H3 Vertrieb',
      'LI Angebote',
      'LI Verkauf',
      'H3 Ohne Team',
      'LI Allgemein',
    ])
  })

  test('a space open to everyone shows at once, however many teams stand above it', async () => {
    const spaces = Array.from({ length: 8 }, (_, n) =>
      makeSpace({ name: `Projekt ${n}`, team: { id: 'team-a', name: 'Vertrieb' } }),
    )
    mockApi(shellRoutes(me, [...spaces, makeSpace({ kind: 'open', name: 'Allgemein' })]))
    await renderApp('/activity')
    await section('spaces').findByRole('link', { name: 'Projekt 0' })
    expect(section('spaces').getByRole('link', { name: 'Allgemein' })).toBeInTheDocument()
    expect(section('spaces').queryByRole('link', { name: 'Projekt 7' })).toBeNull()
  })

  test('without a team the spaces are one list without subheadings', async () => {
    mockApi(shellRoutes(me, [makeSpace({ name: 'Projekt' })]))
    await renderApp('/activity')
    await section('spaces').findByRole('link', { name: 'Projekt' })
    expect(section('spaces').queryByRole('heading', { level: 3 })).toBeNull()
  })

  test('the groups used last are open when the app opens', async () => {
    localStorage.setItem(store, JSON.stringify({ groups: ['agents', 'direct'] }))
    mockApi(shellRoutes(me))
    await renderApp('/activity')
    expect(['Arbeit', 'Bereiche', 'Kanäle', 'Direktnachrichten', 'KI-Agenten'].map(open)).toEqual([
      true,
      false,
      false,
      true,
      true,
    ])
  })

  test('opening a page unfolds its group and is remembered; one she closed stays closed', async () => {
    const lea = dm('Lea Löwe')
    const max = dm('Max Maus')
    mockApi({
      ...shellRoutes(me),
      'GET /api/dms': page([lea, max]),
      'GET /api/conversations/:id': lea,
      'GET /api/conversations/:id/messages': page([]),
    })
    const { user, router } = await renderApp(`/c/${lea.id}`)
    await waitFor(() => expect(open('Direktnachrichten')).toBe(true))
    expect(JSON.parse(localStorage.getItem(store)!)).toMatchObject({
      groups: ['direct'],
      items: { direct: [lea.id] },
    })
    // Closed by hand: it stays closed, and still says where she is.
    await user.click(heading('Direktnachrichten'))
    expect(linksOf('direct')).toEqual(['Lea Löwe'])
    await router.navigate({ to: '/c/$conversationId', params: { conversationId: max.id } })
    await waitFor(() => expect(linksOf('direct')).toEqual(['Max Maus']))
    expect(open('Direktnachrichten')).toBe(false)
  })

  test('a closed group still shows what waits for her', async () => {
    const lea = dm('Lea Löwe')
    mockApi({
      ...shellRoutes(me),
      'GET /api/dms': page([dm('Max Maus'), lea]),
      'GET /api/conversations/unread': page([{ conversation_id: lea.id, unread: 2, mentions: 0 }]),
    })
    await renderApp('/spaces')
    expect(open('Direktnachrichten')).toBe(false)
    expect(await section('direct').findByRole('link', { name: /Lea Löwe/ })).toBeInTheDocument()
    expect(section('direct').queryByRole('link', { name: /Max Maus/ })).toBeNull()
  })

  test('a long group shows seven entries, those used last among them, and all on request', async () => {
    const channels = Array.from({ length: 10 }, (_, i) => makeConversation({ name: `kanal-${i}` }))
    localStorage.setItem(store, JSON.stringify({ items: { channels: [channels[9]!.id] } }))
    mockApi({ ...shellRoutes(me), 'GET /api/channels': page(channels) })
    const { user } = await renderApp('/spaces')
    await section('channels').findByRole('link', { name: 'kanal-9' })
    expect(linksOf('channels')).toEqual([0, 1, 2, 3, 4, 5, 9].map((i) => `kanal-${i}`))
    await user.click(section('channels').getByRole('button', { name: /Weitere anzeigen/ }))
    expect(linksOf('channels')).toHaveLength(10)
    await user.click(section('channels').getByRole('button', { name: /Weniger anzeigen/ }))
    expect(linksOf('channels')).toHaveLength(7)
  })

  test('what was stored and does not read counts as nothing', async () => {
    localStorage.setItem(store, '{"groups": "work", "choices": {"work": 1}, "items": [')
    mockApi(shellRoutes(me))
    await renderApp('/spaces')
    expect(open('Arbeit')).toBe(true)
  })
})

describe('the administration in the sidebar', () => {
  const admin = makeMe([...ADMIN_PERMISSIONS, 'tag.manage'])

  test('elsewhere it is one entry at the foot; there it takes the sidebar, by theme', async () => {
    const space = makeSpace({ name: 'Team Dienste' })
    mockApi({ ...shellRoutes(admin, [space]), 'GET /api/admin/tags': page([]) })
    const { user, router } = await renderApp('/tickets')
    expect(linksOf('admin')).toEqual(['Verwaltung'])
    await user.click(section('admin').getByRole('link', { name: 'Verwaltung' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/admin'))
    expect(section('admin').getByRole('heading', { name: 'Personen und Zugang' })).toBeVisible()
    expect(section('admin').getByRole('link', { name: 'Personen' })).toBeInTheDocument()
    expect(within(nav()).queryByRole('button', { name: 'Arbeit' })).toBeNull()
    await user.click(within(nav()).getByRole('link', { name: 'Tags' }))
    await user.click(within(nav()).getByRole('link', { name: 'Zurück zur App' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/tickets'))
    expect(heading('Arbeit')).toBeInTheDocument()
  })

  test('opened directly, the way back leads to the spaces', async () => {
    mockApi(shellRoutes(admin))
    await renderApp('/admin')
    expect(within(nav()).getByRole('link', { name: 'Zurück zur App' })).toHaveAttribute(
      'href',
      '/spaces',
    )
  })
})
