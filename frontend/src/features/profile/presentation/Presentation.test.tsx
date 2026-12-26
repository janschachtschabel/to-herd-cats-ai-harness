import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test, vi } from 'vitest'
import type { Me } from '@/lib/api'
import { apiError, type Call, makeMe, mockApi, page } from '@/test/api'
import { makeBlob } from '@/test/nodeFile'
import { renderApp } from '@/test/render'
import { middleSquare } from './picture'

function profileApi(user: Partial<Me['user']> = {}, more: Parameters<typeof mockApi>[0] = {}) {
  let me = makeMe(['directory.read'], { id: 'mia', ...user })
  const change = (values: object) => {
    me = { ...me, user: { ...me.user, ...values, version: me.user.version + 1 } }
    return me
  }
  return mockApi({
    'GET /api/auth/me': () => me,
    'GET /api/auth/me/totp': { enabled_at: null, recovery_codes_left: 0, unavailable: null },
    'GET /api/auth/me/sessions': page([]),
    'GET /api/spaces': page([]),
    'PATCH /api/auth/me': (call: Call) => {
      const { version: _, ...values } = call.body as { version: number }
      return change(values)
    },
    'PUT /api/auth/me/photo': () => change({ photo_tag: 'neu' }),
    'DELETE /api/auth/me/photo': () => change({ photo_tag: null }),
    ...more,
  })
}

const section = async () => within(await screen.findByRole('region', { name: 'Dein Profil' }))

describe('one presents oneself to the team', () => {
  test('name, position and introduction are edited together; only changes are sent', async () => {
    const api = profileApi()
    const { user } = await renderApp('/profile')
    const own = await section()
    expect(own.getByRole('link', { name: 'So sehen dich die anderen' })).toHaveAttribute(
      'href',
      '/team/mia',
    )
    await user.click(own.getByRole('button', { name: 'Profil bearbeiten' }))
    await user.type(screen.getByLabelText('Position'), 'Redaktion')
    await user.type(screen.getByLabelText('Vorstellung'), 'Ich schreibe{Enter}und lese.')
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.find('PATCH', '/api/auth/me')[0]?.body).toEqual({
      position: 'Redaktion',
      introduction: 'Ich schreibe\nund lese.',
      version: 1,
    })
    expect(own.getByText('Redaktion')).toBeInTheDocument()
  })

  test('a blank name is refused before it is sent', async () => {
    const api = profileApi()
    const { user } = await renderApp('/profile')
    await user.click((await section()).getByRole('button', { name: 'Profil bearbeiten' }))
    await user.clear(screen.getByLabelText('Name'))
    await user.type(screen.getByLabelText('Name'), '  ')
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    expect(screen.getByLabelText('Name')).toBeInvalid()
    expect(api.find('PATCH', '/api/auth/me')).toEqual([])
  })
})

describe('the picture', () => {
  const file = new File(['png'], 'ich.png', { type: 'image/png' })

  beforeEach(() => {
    vi.stubGlobal(
      'createImageBitmap',
      vi.fn(async () => ({ width: 400, height: 300, close: () => undefined })),
    )
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue({
      fillRect: () => undefined,
      drawImage: () => undefined,
    } as never)
    vi.spyOn(HTMLCanvasElement.prototype, 'toBlob').mockImplementation((done) =>
      done(makeBlob('jpeg', 'image/jpeg')),
    )
    return () => vi.unstubAllGlobals()
  })

  test('the middle square is taken', () => {
    expect(middleSquare(400, 300)).toEqual({ x: 50, y: 0, side: 300 })
    expect(middleSquare(301, 400)).toEqual({ x: 0, y: 49, side: 301 })
  })

  test('is redrawn as JPEG and sent; it can be taken away again', async () => {
    const api = profileApi()
    const { user } = await renderApp('/profile')
    const own = await section()
    await user.upload(own.getByLabelText('Bild auswählen', { selector: 'input' }), file)
    await own.findByRole('button', { name: 'Bild ändern' })
    const sent = api.find('PUT', '/api/auth/me/photo')
    expect(sent).toHaveLength(1)
    expect(sent[0]!.headers.get('Content-Type')).toBe('image/jpeg')
    expect(sent[0]!.query.get('version')).toBe('1')
    await user.click(own.getByRole('button', { name: 'Bild entfernen' }))
    await own.findByRole('button', { name: 'Bild auswählen' })
    expect(api.find('DELETE', '/api/auth/me/photo')[0]!.query.get('version')).toBe('2')
  })

  test('another change meanwhile does not stop it', async () => {
    let first = true
    const api = profileApi(
      {},
      {
        'PUT /api/auth/me/photo': () => {
          if (!first) return makeMe(['directory.read'], { id: 'mia', photo_tag: 'neu', version: 3 })
          first = false
          return apiError(409, 'users.version_conflict')
        },
      },
    )
    const { user } = await renderApp('/profile')
    const own = await section()
    await user.upload(own.getByLabelText('Bild auswählen', { selector: 'input' }), file)
    await own.findByRole('button', { name: 'Bild ändern' })
    expect(api.find('PUT', '/api/auth/me/photo')).toHaveLength(2)
  })

  test('a file that is no picture is said, and nothing is sent', async () => {
    vi.stubGlobal('createImageBitmap', vi.fn().mockRejectedValue(new Error('x')))
    const api = profileApi()
    const { user } = await renderApp('/profile')
    const own = await section()
    await user.upload(own.getByLabelText('Bild auswählen', { selector: 'input' }), file)
    expect(await own.findByRole('alert')).toHaveTextContent('kann dein Browser nicht als Bild')
    expect(api.find('PUT', '/api/auth/me/photo')).toEqual([])
  })
})
