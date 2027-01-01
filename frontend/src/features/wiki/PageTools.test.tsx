import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import type { SpaceRole } from '@/lib/api'
import { apiError, makeMe, makePage, makeSpace, mockApi, nodeOf, page } from '@/test/api'
import { renderApp } from '@/test/render'

const me = makeMe([])
const space = makeSpace({ name: 'Handbuch' })
const at = (slug: string, more = {}) =>
  makePage({ space_id: space.id, title: slug, slug, path: slug, ...more })
const protocol = at('Wochenrunde', { is_template: true })
const plain = at('Urlaub')
const SLOW = { timeout: 10_000 }

function wikiApi(role: SpaceRole, more: Parameters<typeof mockApi>[0] = {}) {
  const roleSpace = { ...space, my_role: role }
  const pages = [protocol, plain]
  return mockApi({
    'GET /api/auth/me': me,
    'GET /api/spaces': page([roleSpace]),
    'GET /api/spaces/:id': roleSpace,
    'GET /api/spaces/:id/pages/tree': page(pages.map(nodeOf)),
    'GET /api/spaces/:id/pages/by-path': (call) =>
      pages.find((p) => p.path === call.query.get('path')) ?? apiError(404, 'page.not_found'),
    'GET /api/tags': page([]),
    'GET /api/favorites': page([]),
    'GET /api/pages/:id/attachments': page([]),
    ...more,
  })
}
const bodyOf = (api: ReturnType<typeof mockApi>, method: string, end: string) =>
  api.calls.find((c) => c.method === method && c.path.endsWith(end))?.body as
    Record<string, unknown> | undefined

beforeEach(() => localStorage.clear())

describe('templates', () => {
  async function newPage(choice: string) {
    const api = wikiApi('editor', { 'POST /api/spaces/:id/pages': at('Neu') })
    const { user } = await renderApp(`/spaces/${space.id}`)
    await user.click(await screen.findByRole('button', { name: 'Neue Seite' }, SLOW))
    const dialog = await screen.findByRole('dialog')
    await user.type(within(dialog).getByLabelText('Titel'), 'Neu')
    const templates = within(dialog).getByLabelText('Vorlage')
    await within(templates).findByRole('option', { name: 'Wochenrunde' })
    await user.selectOptions(templates, choice)
    await user.click(within(dialog).getByRole('button', { name: 'Anlegen' }))
    await waitFor(() => expect(bodyOf(api, 'POST', '/pages')).toBeDefined())
    return bodyOf(api, 'POST', '/pages')!
  }

  test('a template of the space is named, the server copies it', async () => {
    const sent = await newPage('Wochenrunde')
    expect(sent).toMatchObject({ title: 'Neu', template_id: protocol.id })
    expect(sent).not.toHaveProperty('content_md')
  })

  test('a built-in one sends its text in the language of the interface', async () => {
    const sent = await newPage('Besprechung')
    expect(sent.content_md).toContain('## Nächste Schritte')
    expect(sent).not.toHaveProperty('template_id')
  })

  test('who may change a page offers it as a template from its menu', async () => {
    const marked = { ...plain, is_template: true, version: plain.version + 1 }
    const api = wikiApi('editor', { 'PUT /api/pages/:id/template': marked })
    const { user } = await renderApp(`/spaces/${space.id}/p/Urlaub`)
    await user.click(await screen.findByRole('button', { name: 'Weitere Aktionen' }, SLOW))
    await user.click(await screen.findByRole('menuitem', { name: 'Als Vorlage verwenden' }))
    expect(await screen.findByText(/steht jetzt unter „Neue Seite“/)).toBeInTheDocument()
    expect(bodyOf(api, 'PUT', '/template')).toEqual({ is_template: true, version: plain.version })
  })
})

describe('watching a page', () => {
  const off = { watching: false, with_children: false, above: null }

  test('one chooses this page or all below it, and sees when it is watched from above', async () => {
    const api = wikiApi('viewer', {
      'GET /api/pages/:id/watch': { ...off, above: { id: protocol.id, title: 'Wochenrunde' } },
      'PUT /api/pages/:id/watch': { status: 204, body: null },
    })
    const { user } = await renderApp(`/spaces/${space.id}/p/Urlaub`)
    await user.click(await screen.findByRole('button', { name: 'Beobachten: an' }, SLOW))
    expect(await screen.findByText(/Du beobachtest „Wochenrunde“/)).toBeInTheDocument()
    expect(screen.getByRole('menuitemradio', { name: 'Nicht beobachten' })).toBeChecked()
    await user.click(screen.getByRole('menuitemradio', { name: 'Mit allen Seiten darunter' }))
    await waitFor(() => expect(bodyOf(api, 'PUT', '/watch')).toEqual({ with_children: true }))
  })

  test('nothing is offered where the server refuses it', async () => {
    const api = wikiApi('viewer', {
      'GET /api/pages/:id/watch': () => apiError(404, 'page.not_found'),
    })
    await renderApp(`/spaces/${space.id}/p/Urlaub`)
    await screen.findByRole('button', { name: 'Favorit' }, SLOW)
    await waitFor(() => expect(api.calls.some((c) => c.path.endsWith('/watch'))).toBe(true))
    expect(screen.queryByRole('button', { name: /Beobachten/ })).not.toBeInTheDocument()
  })
})
