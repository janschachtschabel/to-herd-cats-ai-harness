import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { FileHit, SearchHit } from '@/lib/api'
import { makeMe, makePage, makeSpace, mockApi, nodeOf, page } from '@/test/api'
import { renderApp } from '@/test/render'

// The palette's file hits (plan M5 rest Task 6), apart from CommandPalette.test.tsx.
const space = makeSpace({ name: 'Handbuch', my_role: 'viewer' })
const urlaub = makePage({ space_id: space.id, title: 'Urlaub', path: 'urlaub' })

function hit(overrides: Partial<SearchHit> = {}): SearchHit {
  return {
    type: 'page',
    id: urlaub.id,
    space_id: space.id,
    space_name: space.name,
    title: 'Urlaub',
    path: 'urlaub',
    snippet: 'Der ⟦Urlaub⟧',
    score: 1,
    ...overrides,
  }
}

describe('file hits (plan M5 rest Task 6)', () => {
  const fileHit: FileHit = {
    type: 'file',
    id: 'file-1',
    filename: 'preise 2027.csv',
    page_id: urlaub.id,
    page_title: 'Urlaub',
    space_id: space.id,
    space_name: space.name,
    snippet: 'Der ⟦Rabatt⟧ <b>gilt</b>',
    score: 3,
  }

  function fileApi() {
    return mockApi({
      ...{
        'GET /api/auth/me': makeMe([]),
        'GET /api/spaces': page([space]),
        'GET /api/spaces/:id': space,
        'GET /api/spaces/:id/pages/tree': page([nodeOf(urlaub)]),
        'GET /api/spaces/:id/pages/by-path': urlaub,
        'GET /api/pages/:id': urlaub,
        'GET /api/tags': page([]),
        'GET /api/pages/:id/attachments': page([]),
      },
      'GET /api/search': (call) =>
        page(call.query.get('types') === 'file' ? [fileHit] : [fileHit, hit()]),
    })
  }

  test('a file hit names the file, its page, its space and the place found', async () => {
    fileApi()
    const { user } = await renderApp('/spaces')
    await user.keyboard('{Control>}k{/Control}')
    await user.type(await screen.findByRole('combobox', { name: 'Suchbegriff' }), 'rabatt')
    const first = (await screen.findAllByRole('option'))[0]!
    expect(within(first).getByText('preise 2027.csv')).toBeInTheDocument()
    expect(within(first).getByText('an „Urlaub“')).toBeInTheDocument()
    expect(within(first).getByText('Handbuch')).toBeInTheDocument()
    expect(within(first).getByText('Rabatt', { selector: 'mark' })).toBeInTheDocument()
    expect(first.querySelector('b')).toBeNull()
  })

  test('Enter opens the file’s page without its discussion', async () => {
    fileApi()
    const { router, user } = await renderApp('/spaces')
    await user.keyboard('{Control>}k{/Control}')
    await user.type(await screen.findByRole('combobox', { name: 'Suchbegriff' }), 'rabatt')
    await screen.findAllByRole('option')
    await user.keyboard('{Enter}')
    await waitFor(() => expect(router.state.location.pathname).toBe(`/spaces/${space.id}/p/urlaub`))
    expect(router.state.location.search).toEqual({})
  })

  test('„Nur Dateien“ asks for files alone', async () => {
    const api = fileApi()
    const { user } = await renderApp('/spaces')
    await user.keyboard('{Control>}k{/Control}')
    await user.click(await screen.findByRole('checkbox', { name: 'Nur Dateien' }))
    await user.type(screen.getByRole('combobox', { name: 'Suchbegriff' }), 'rabatt')
    await waitFor(() => expect(screen.getAllByRole('option')).toHaveLength(1))
    expect(api.find('GET', '/api/search').at(-1)?.query.get('types')).toBe('file')
  })
})
