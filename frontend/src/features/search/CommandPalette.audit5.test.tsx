import { screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, test, vi } from 'vitest'
import type { SearchHit } from '@/lib/api'
import { makeMe, makePage, makeSpace, mockApi, nodeOf, page } from '@/test/api'
import { renderApp } from '@/test/render'

const space = makeSpace({ name: 'Handbuch', my_role: 'viewer' })
const urlaub = makePage({ space_id: space.id, title: 'Urlaub', path: 'urlaub' })

function hit(id: string): SearchHit {
  return {
    type: 'page',
    id,
    space_id: space.id,
    space_name: space.name,
    title: `Treffer ${id}`,
    path: 'urlaub',
    snippet: '',
    score: 1,
  }
}

async function searched() {
  mockApi({
    'GET /api/auth/me': makeMe([]),
    'GET /api/spaces': page([space]),
    'GET /api/spaces/:id': space,
    'GET /api/spaces/:id/pages/tree': page([nodeOf(urlaub)]),
    'GET /api/spaces/:id/pages/by-path': urlaub,
    'GET /api/tags': page([]),
    'GET /api/pages/:id/attachments': page([]),
    'GET /api/search': (call) =>
      page(
        call.query.get('q') === 'urlaub' ? Array.from({ length: 20 }, (_, i) => hit(`h${i}`)) : [],
      ),
  })
  const { router, user } = await renderApp('/spaces')
  await user.keyboard('{Control>}k{/Control}')
  await user.type(await screen.findByRole('combobox', { name: 'Suchbegriff' }), 'urlaub')
  expect(await screen.findAllByRole('option')).toHaveLength(20)
  return { router, user }
}

afterEach(() => vi.restoreAllMocks())

describe('the palette from the keyboard (audit 5)', () => {
  // The list scrolls (60 % of the window) while the focus stays in the field, so the
  // browser never brings the chosen hit into view by itself.
  test('AU5-2: the hit chosen with the arrow keys is brought into view', async () => {
    const { user } = await searched()
    const shown = vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => undefined)
    await user.keyboard('{ArrowUp}') // from the first to the last hit
    const last = screen.getAllByRole('option').at(-1)!
    expect(last).toHaveAttribute('aria-selected', 'true')
    expect(shown.mock.contexts).toContain(last)
  })

  test('AU5-3: Enter right after typing on never opens a hit of the text before', async () => {
    const { router, user } = await searched()
    await user.keyboard('splan{Enter}') // "urlaubsplan", within the 250 ms of the debounce
    await waitFor(() => expect(router.state.status).toBe('idle'))
    expect(router.state.location.pathname).toBe('/spaces')
  })
})
