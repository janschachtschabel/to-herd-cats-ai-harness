import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import type { Me } from '@/lib/api'
import { apiError, type Call, makeMe, makePage, makeSpace, mockApi, nodeOf, page } from '@/test/api'
import { makeBlob, makeFile } from '@/test/nodeFile'
import { renderApp } from '@/test/render'

// Review of the people's profiles and a space's files (24 Dec 2026).

describe('one’s own profile', () => {
  test('taking the picture away leaves the focus on the page', async () => {
    let me: Me = makeMe(['directory.read'], { id: 'mia', photo_tag: 'alt' })
    mockApi({
      'GET /api/auth/me': () => me,
      'GET /api/spaces': page([]),
      'DELETE /api/auth/me/photo': () =>
        (me = { ...me, user: { ...me.user, photo_tag: null, version: 2 } }),
    })
    const { user } = await renderApp('/profile')
    const own = within(await screen.findByRole('region', { name: 'Dein Profil' }))
    await user.click(own.getByRole('button', { name: 'Bild entfernen' }))
    await own.findByRole('button', { name: 'Bild auswählen' })
    await waitFor(() => expect(document.activeElement).not.toBe(document.body))
  })

  test('a picture that arrives while the form is open is no conflict with oneself', async () => {
    vi.stubGlobal('createImageBitmap', async () => ({ width: 9, height: 9, close: () => {} }))
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue({
      fillRect: () => {},
      drawImage: () => {},
    } as never)
    vi.spyOn(HTMLCanvasElement.prototype, 'toBlob').mockImplementation((done) =>
      done(makeBlob('jpeg', 'image/jpeg')),
    )
    let me: Me = makeMe(['directory.read'], { id: 'mia' })
    let arrive = () => {}
    const sent = new Promise<void>((done) => (arrive = done))
    mockApi({
      'GET /api/auth/me': () => me,
      'GET /api/spaces': page([]),
      'PUT /api/auth/me/photo': async () => {
        await sent
        return (me = { ...me, user: { ...me.user, photo_tag: 'neu', version: 2 } })
      },
      'PATCH /api/auth/me': (call: Call) =>
        (call.body as { version: number }).version === me.user.version
          ? me
          : apiError(409, 'users.version_conflict'),
    })
    const { user, queryClient } = await renderApp('/profile')
    const own = within(await screen.findByRole('region', { name: 'Dein Profil' }))
    await user.upload(
      own.getByLabelText('Bild auswählen', { selector: 'input' }),
      new File(['x'], 'ich.png', { type: 'image/png' }),
    )
    expect(own.getByRole('button', { name: 'Profil bearbeiten' })).toBeDisabled()
    arrive()
    await own.findByText('Dein neues Bild ist gespeichert.')
    expect(queryClient.getQueryData<Me>(['auth', 'me'])?.user.version).toBe(2)
    await user.click(own.getByRole('button', { name: 'Profil bearbeiten' }))
    await user.type(screen.getByLabelText('Position'), 'Redaktion')
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    vi.unstubAllGlobals()
  })
})

describe('a space’s files', () => {
  const filesApi = () => {
    const space = makeSpace({ id: 's-1', my_role: 'editor' })
    return mockApi({
      'GET /api/auth/me': makeMe([], { id: 'mia' }),
      'GET /api/spaces': page([space]),
      'GET /api/spaces/s-1': space,
      'GET /api/spaces/s-1/pages/tree': page([nodeOf(makePage({ id: 'p-2', title: 'Angebote' }))]),
      'GET /api/spaces/s-1/files': page([]),
      'POST /api/spaces/s-1/files/page': { page_id: 'p-9', title: 'Kram' },
      'POST /api/pages/p-9/attachments': { status: 201, body: {} },
      'POST /api/pages/p-2/attachments': { status: 201, body: {} },
    })
  }

  test('the text does not name a page the space does not have (renamed, other language)', async () => {
    filesApi()
    const { user } = await renderApp('/spaces/s-1/files')
    await user.upload(
      await screen.findByLabelText('Dateien ablegen', { selector: 'input' }),
      makeFile('a.txt'),
    )
    await screen.findByText('1 Datei liegt jetzt auf der Seite „Kram“.')
    expect(screen.queryByText(/auf die Seite „Ablage“/)).toBeNull()
  })

  test('the page a file goes to can be chosen', async () => {
    const api = filesApi()
    const { user } = await renderApp('/spaces/s-1/files')
    await user.selectOptions(
      await screen.findByRole('combobox', { name: 'Auf die Seite' }),
      'Angebote',
    )
    await user.upload(
      screen.getByLabelText('Dateien ablegen', { selector: 'input' }),
      makeFile('a.txt'),
    )
    await screen.findByText('1 Datei liegt jetzt auf der Seite „Angebote“.')
    expect(api.find('POST', '/api/pages/p-2/attachments')).toHaveLength(1)
    expect(api.find('POST', '/api/spaces/s-1/files/page')).toHaveLength(0)
  })
})
