import { screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi } from '@/test/api'
import { makeDriveItem, makeDriveLink } from '@/test/drive'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const team = makeSpace({ id: 'space-1', name: 'Vertrieb', my_role: 'editor' })
const folder = makeDriveLink({
  id: 'link-f',
  title: 'Verträge',
  kind: 'folder',
  target: 'space',
  page_id: null,
  space_id: 'space-1',
})

function api(extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(makeMe(['drive.connect']), [team]),
    'GET /api/drive/search': {
      items: [{ file: makeDriveItem({ name: 'Rahmenvertrag.pdf' }), link: folder }],
      next_cursor: null,
      truncated: true,
    },
    ...extra,
  })
}

afterEach(() => sessionStorage.clear())

describe('the Drive search', () => {
  test('Google is asked only for a text sent; each hit names the link it came through', async () => {
    const mocked = api()
    const { user } = await renderApp('/drive/search')
    const field = await screen.findByLabelText('Suchbegriff')
    await user.type(field, 'Vertrag')
    expect(mocked.find('GET', '/api/drive/search')).toHaveLength(0)
    await user.click(screen.getByRole('button', { name: 'Suchen' }))
    const results = await screen.findByRole('list', { name: 'Treffer' })
    expect(within(results).getByText('Rahmenvertrag.pdf')).toBeInTheDocument()
    expect(within(results).getByText('In „Verträge“')).toBeInTheDocument()
    expect(within(results).getByRole('link', { name: 'zum Bereich' })).toBeInTheDocument()
    expect(screen.getByText('Nicht alle Ordner konnten durchsucht werden.')).toBeInTheDocument()
    await waitFor(() => expect(mocked.find('GET', '/api/drive/search')).toHaveLength(1))
    expect(mocked.find('GET', '/api/drive/search')[0]!.query.get('q')).toBe('Vertrag')
  })

  test('the consent’s end is worded and leads back where it started', async () => {
    sessionStorage.setItem('herd.drive.return', '/spaces/space-1')
    api({ 'GET /api/spaces/:id': team })
    const { user, router } = await renderApp('/drive/connected?status=other_account')
    expect(
      await screen.findByText(
        'Du hast ein anderes Google-Konto gewählt als das dieser Verbindung. Es wurde nichts geändert.',
      ),
    ).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Zurück' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/spaces/space-1'))
  })
})
