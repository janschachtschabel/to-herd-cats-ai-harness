import { screen, waitFor, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import { makeMe, makePage, mockApi, page } from '@/test/api'
import { makeActivity, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

test('a changed page one watches: who, which page, where; it opens the page', async () => {
  const watched = makePage({ id: 'p-9', title: 'Urlaubsregeln', path: 'urlaubsregeln' })
  const entry = makeActivity({
    reason: 'page_watch',
    snippet: '',
    conversation: null,
    message_id: null,
    page: { id: 'p-9', title: 'Urlaubsregeln', space_id: watched.space_id, space_name: 'Team' },
  })
  const api = mockApi({
    ...shellRoutes(makeMe([])),
    'GET /api/activity': page([entry]),
    'GET /api/pages/:id': watched,
    'POST /api/activity/:id/read': { status: 204 },
  })
  const { user, router } = await renderApp('/activity')
  const text = 'hat die Seite „Urlaubsregeln“ im Bereich Team geändert'
  const row = (await screen.findByText(new RegExp(text), {}, { timeout: 10_000 })).closest('li')!
  expect(row).toHaveTextContent(`${entry.author!.name} ${text}`)
  await user.click(within(row).getByRole('button', { name: 'Öffnen' }))
  await waitFor(() => expect(router.state.location.pathname).not.toBe('/activity'))
  expect(api.calls.some((call) => call.path === '/api/pages/p-9')).toBe(true)
})
