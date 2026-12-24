import { screen, waitFor } from '@testing-library/react'
import { expect, test } from 'vitest'
import type { SearchHit } from '@/lib/api'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'

const space = makeSpace({ name: 'Handbuch', my_role: 'viewer' })
const hit: SearchHit = {
  type: 'page',
  id: 'a',
  space_id: space.id,
  space_name: space.name,
  title: 'Erholung',
  path: 'erholung',
  snippet: 'Erholung',
  score: 1,
}

/** RA12-1 (review of M5 Task 12): a combined list's next page is refused with 422 when
 *  this process has no vector for it; the hits already found must stay. */
test('a refused further page leaves the hits that are shown', async () => {
  const api = mockApi({
    'GET /api/auth/me': makeMe([]),
    'GET /api/spaces': page([space]),
    'GET /api/search': (call) =>
      call.query.get('cursor')
        ? {
            status: 422,
            body: {
              error: { code: 'validation_failed', message: 'invalid cursor', trace_id: '0' },
            },
          }
        : { items: [hit], next_cursor: 'c' },
  })
  const { user } = await renderApp('/spaces')
  await user.click(screen.getByRole('button', { name: /Suche/ }))
  await user.type(await screen.findByRole('combobox', { name: 'Suchbegriff' }), 'urlaub')
  await screen.findByRole('option')
  await user.click(screen.getByRole('button', { name: 'Mehr laden' }))
  await waitFor(() =>
    expect(api.calls.some((c) => c.path === '/api/search' && c.query.get('cursor'))).toBe(true),
  )
  await screen.findByRole('alert', {}, { timeout: 10_000 })
  expect(screen.getByRole('option')).toHaveTextContent('Erholung')
}, 20_000)
