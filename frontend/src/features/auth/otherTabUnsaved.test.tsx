import { act, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import type { Me } from '@/lib/api'
import { apiError, makeMe, makePage, makeSpace, mockApi, nodeOf, page } from '@/test/api'
import { renderApp } from '@/test/render'

const other = new BroadcastChannel('herd.signedIn')
const settle = () => act(() => new Promise<void>((r) => setTimeout(r, 400)))
const tell = async (id: string) => {
  localStorage.setItem('herd.signedIn', id)
  other.postMessage(id)
  await settle()
}
const BEN = makeMe([], { id: 'ben', name: 'Ben Berg' })
const space = makeSpace({ name: 'Handbuch', my_role: 'editor' })

async function bensText() {
  let me: Me | null = BEN
  const as =
    <T,>(body: () => T) =>
    () =>
      me ? body() : apiError(401, 'auth.required')
  const server = makePage({ space_id: space.id, content_md: 'alt' })
  const api = mockApi({
    'GET /api/auth/me': as(() => me),
    'GET /api/setup/status': { open: false },
    'GET /api/auth/providers': page([]),
    'GET /api/spaces': as(() => page([space])),
    'GET /api/spaces/:id': as(() => space),
    'GET /api/spaces/:id/pages/tree': as(() => page([nodeOf(server)])),
    'GET /api/spaces/:id/pages/by-path': as(() => server),
    'GET /api/pages/:id': as(() => server),
    'GET /api/tags': as(() => page([])),
    'GET /api/pages/:id/attachments': as(() => page([])),
    'PATCH /api/pages/:id': as(() => ({ ...server, content_md: 'x', version: 2 })),
  })
  const app = await renderApp(`/spaces/${space.id}/p/handbuch?view=edit`)
  await app.user.type(await screen.findByLabelText('Markdown'), ' und Bens Satz')
  const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false) // she stays
  return { ...app, api, confirm, session: (now: Me | null) => void (me = now) }
}
const save = async (user: Awaited<ReturnType<typeof bensText>>['user']) => {
  const form = await screen.findByRole('form', { name: 'Seite bearbeiten' })
  await user.click(within(form).getByRole('button', { name: 'Speichern' }))
  await settle()
}

describe('unsaved text of the same person', () => {
  test('a session that ended, she stays, and signs in again in a second tab', async () => {
    const tab = await bensText()
    tab.session(null)
    await act(() => tab.queryClient.invalidateQueries({ queryKey: ['wiki'] })) // 401: any read of the app
    await settle()
    await waitFor(() => expect(tab.confirm).toHaveBeenCalled())
    expect(screen.getByLabelText('Markdown')).toHaveValue('alt und Bens Satz')
    tab.confirm.mockClear()
    tab.session(BEN)
    await tell('ben')
    expect(tab.confirm).not.toHaveBeenCalled()
    expect(await screen.findByLabelText('Markdown')).toHaveValue('alt und Bens Satz')
  })

  test('signed out in the second tab, she stays, and signs in again there', async () => {
    const tab = await bensText()
    tab.session(null)
    await tell('')
    expect(tab.confirm).toHaveBeenCalled()
    expect(screen.getByLabelText('Markdown')).toHaveValue('alt und Bens Satz')
    await save(tab.user)
    expect(
      screen
        .getAllByRole('alert')
        .map((e) => e.textContent)
        .join(),
    ).toContain('Du bist hier nicht mehr angemeldet.')
    tab.session(BEN)
    await tell('ben')
    expect(await screen.findByLabelText('Markdown')).toHaveValue('alt und Bens Satz')
  })

  test('signed out in the second tab, she stays; then somebody else signs in there', async () => {
    const tab = await bensText()
    tab.session(null)
    await tell('')
    expect(tab.confirm).toHaveBeenCalled()
    tab.session(makeMe([], { id: 'eva', name: 'Eva Engel' }))
    await tell('eva')
    expect(screen.queryByDisplayValue('alt und Bens Satz')).toBeNull()
    expect(await screen.findByRole('button', { name: /Eva Engel/ })).toBeInTheDocument()
  })
})
