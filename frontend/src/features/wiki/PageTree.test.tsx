import { cleanup, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import type { SpaceRole, WikiPage } from '@/lib/api'
import { apiError, makeMe, makePage, makeSpace, mockApi, nodeOf, page } from '@/test/api'
import { renderApp } from '@/test/render'

const me = makeMe([])
const space = makeSpace({ name: 'Handbuch' })
const made = (title: string, parent?: WikiPage) => {
  const slug = title.toLowerCase()
  return makePage({
    space_id: space.id,
    parent_id: parent?.id ?? null,
    title,
    slug,
    path: parent ? `${parent.path}/${slug}` : slug,
  })
}
const start = made('Start')
const holiday = made('Urlaub', start)
const forms = made('Formulare', holiday)
const memory = makePage({
  space_id: space.id,
  title: '_agenten',
  slug: '_agenten',
  path: '_agenten',
})
const others = ['Anreise', 'Büro', 'Kasse', 'Reisen', 'Technik', 'Verkauf'].map((t) => made(t))
const pages = [start, holiday, forms, ...others, memory]

function treeApi(role: SpaceRole, listed = pages) {
  const roleSpace = { ...space, my_role: role }
  return mockApi({
    'GET /api/auth/me': me,
    'GET /api/spaces': page([roleSpace]),
    'GET /api/spaces/:id': roleSpace,
    'GET /api/spaces/:id/pages/tree': page(listed.map(nodeOf)),
    'GET /api/spaces/:id/pages/by-path': (call) =>
      listed.find((p) => p.path === call.query.get('path')) ?? apiError(404, 'page.not_found'),
    'GET /api/tags': page([]),
    'GET /api/pages/:id/attachments': page([]),
  })
}
const SLOW = { timeout: 10_000 }
const item = (name: string) => screen.findByRole('treeitem', { name }, SLOW)
const names = () =>
  within(screen.getByRole('tree'))
    .getAllByRole('treeitem')
    .map((el) => document.getElementById(el.getAttribute('aria-labelledby')!)!.textContent)

beforeEach(() => localStorage.clear())

describe('the page tree', () => {
  test('a word keeps the pages whose title holds it, below the pages above them', async () => {
    treeApi('viewer')
    const { user } = await renderApp(`/spaces/${space.id}`)
    const begin = await item('Start')
    await user.click(within(begin).getAllByRole('button', { name: 'Zuklappen' })[0]!)
    const field = screen.getByRole('searchbox', { name: 'Seiten nach Titel filtern' })
    await user.type(field, 'formu')
    // A folded page does not hide what is looked for.
    expect(names()).toEqual(['Start', 'Urlaub', 'Formulare'])
    await user.type(field, 'x')
    expect(screen.getByText('Keine Seite hat diesen Titel.')).toBeInTheDocument()
    await user.clear(field)
    expect(names()).not.toContain('Urlaub')
  })

  test('another space starts with its own tree, not with the words typed here', async () => {
    const other = makeSpace({ name: 'Werkstatt' })
    mockApi({
      'GET /api/auth/me': me,
      'GET /api/spaces': page([space, other]),
      'GET /api/spaces/:id': (_call, params) => (params.id === other.id ? other : space),
      'GET /api/spaces/:id/pages/tree': page(pages.map(nodeOf)),
      'GET /api/tags': page([]),
    })
    const { user } = await renderApp(`/spaces/${space.id}`)
    const go = async (name: string) => {
      await user.click(await screen.findByRole('link', { name }, SLOW))
      await screen.findByRole('heading', { level: 1, name: new RegExp(name) })
    }
    // Both read already: nothing loads in between that would take the field away.
    await go('Werkstatt')
    await screen.findByRole('searchbox')
    await go('Handbuch')
    await user.type(await screen.findByRole('searchbox'), 'formu')
    await go('Werkstatt')
    expect(screen.getByRole('searchbox')).toHaveValue('')
  })

  test('a few pages need no filter', async () => {
    treeApi('viewer', [start, holiday])
    await renderApp(`/spaces/${space.id}`)
    await item('Urlaub')
    expect(screen.queryByRole('searchbox')).toBeNull()
  })

  test('each page takes a page below it, but not the memory of agents', async () => {
    treeApi('editor')
    const { user } = await renderApp(`/spaces/${space.id}`)
    await item('Start')
    expect(screen.queryByRole('button', { name: 'Unterseite von „_agenten“ anlegen' })).toBeNull()
    await user.click(screen.getByRole('button', { name: 'Unterseite von „Urlaub“ anlegen' }))
    const dialog = await screen.findByRole('dialog')
    expect(within(dialog).getByLabelText('Übergeordnete Seite')).toHaveValue(holiday.id)
  })

  test('a reader is offered no new page', async () => {
    treeApi('viewer')
    await renderApp(`/spaces/${space.id}`)
    await item('Start')
    expect(screen.queryByRole('button', { name: /^Unterseite von/ })).toBeNull()
  })

  test('what was folded stays folded, as ids alone; the page one opens is shown', async () => {
    treeApi('viewer')
    const first = await renderApp(`/spaces/${space.id}`)
    await first.user.click(
      within(await item('Start')).getAllByRole('button', { name: 'Zuklappen' })[0]!,
    )
    expect(await item('Start')).toHaveAttribute('aria-expanded', 'false')
    const stored = JSON.stringify({ ...localStorage })
    expect(stored).toContain(start.id)
    expect(stored).not.toContain('Start')
    cleanup()
    await renderApp(`/spaces/${space.id}`)
    expect(await item('Start')).toHaveAttribute('aria-expanded', 'false')
    cleanup()
    const { user } = await renderApp(`/spaces/${space.id}/p/${forms.path}`)
    expect(await item('Formulare')).toHaveAttribute('aria-current', 'page')
    // Folding it again is her choice.
    await user.click(within(await item('Start')).getAllByRole('button', { name: 'Zuklappen' })[0]!)
    expect(screen.queryByRole('treeitem', { name: 'Formulare' })).toBeNull()
  })

  test('one page is in the tab order, also once the one before is folded away', async () => {
    treeApi('viewer')
    const { user } = await renderApp(`/spaces/${space.id}/p/${holiday.path}`)
    await waitFor(async () => expect(await item('Urlaub')).toHaveAttribute('tabindex', '0'), SLOW)
    ;(await item('Urlaub')).focus()
    await user.click(within(await item('Start')).getAllByRole('button', { name: 'Zuklappen' })[0]!)
    const stops = screen.getAllByRole('treeitem').filter((el) => el.tabIndex === 0)
    expect(stops).toHaveLength(1)
  })

  test('the link to a page is copied from its menu, and holds when the page moves', async () => {
    treeApi('viewer')
    const { user } = await renderApp(`/spaces/${space.id}/p/${holiday.path}`)
    await user.click(await screen.findByRole('button', { name: 'Weitere Aktionen' }, SLOW))
    await user.click(await screen.findByRole('menuitem', { name: 'Link kopieren' }))
    expect(await screen.findByText('Link kopiert.')).toBeInTheDocument()
    expect(await navigator.clipboard.readText()).toBe(
      `${window.location.origin}/go/page/${holiday.id}?file=true`,
    )
  })
})
