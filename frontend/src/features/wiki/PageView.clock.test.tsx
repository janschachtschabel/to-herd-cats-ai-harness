import { act, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { apiError, makeMe, makePage, makeSpace, mockApi, nodeOf, page } from '@/test/api'
import { renderApp } from '@/test/render'

const text = vi.hoisted(() => ({ read: 0 }))
vi.mock('./MarkdownContent', () => ({
  MarkdownContent: () => {
    text.read += 1
    return <p>Der Text der Seite</p>
  },
}))
afterEach(() => vi.useRealTimers())

test("the clock moves the page's time on without reading its text anew", async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  const space = { ...makeSpace(), my_role: 'viewer' as const }
  const shown = makePage({
    space_id: space.id,
    title: 'Start',
    slug: 'start',
    path: 'start',
    content_md: 'Der Text der Seite',
    updated_at: new Date().toISOString(),
  })
  mockApi({
    'GET /api/auth/me': makeMe([]),
    'GET /api/spaces': page([space]),
    'GET /api/spaces/:id': space,
    'GET /api/spaces/:id/pages/tree': page([nodeOf(shown)]),
    'GET /api/spaces/:id/pages/by-path': (call) =>
      call.query.get('path') === 'start' ? shown : apiError(404, 'page.not_found'),
    'GET /api/tags': page([]),
    'GET /api/pages/:id/attachments': page([]),
  })
  await renderApp(`/spaces/${space.id}/p/start`)
  await screen.findByText('Der Text der Seite')
  await screen.findByText(/gerade eben/)
  await act(() => vi.advanceTimersByTimeAsync(1_000))
  const before = text.read
  await act(() => vi.advanceTimersByTimeAsync(5.5 * 60_000))
  expect(screen.getByText(/vor 5 Minuten/)).toBeVisible()
  expect(text.read).toBe(before)
})
