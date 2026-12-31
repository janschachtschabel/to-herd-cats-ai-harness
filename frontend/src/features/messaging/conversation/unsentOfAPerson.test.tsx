import { act, cleanup, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, test } from 'vitest'
import { meQuery } from '@/features/auth/queries'
import { noteSignedIn } from '@/lib/signedIn'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeConversation, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

/** What one has written and not sent is kept in the tab's memory, beyond the views. It
 *  belongs to that person: signing out and in again does not load the page anew. */
const CHANNEL = makeConversation({ id: 'c-1' })

afterEach(() => {
  noteSignedIn(null)
  noteSignedIn('somebody-else')
})

function app(id: string, path: string) {
  const space = makeSpace({ id: 'space-1', name: 'Handbuch', my_role: 'editor' })
  const shell = shellRoutes(makeMe(['ai.use'], { id }), [space])
  mockApi({
    ...shell,
    'GET /api/assistant': {
      ...shell['GET /api/assistant'],
      available: true,
      has_model: true,
      agent_id: 'a-1',
    },
    'GET /api/assistant/chats': page([]),
    'GET /api/spaces/:id': space,
    'GET /api/conversations/:id': CHANNEL,
    'GET /api/conversations/:id/messages': page([]),
    'POST /api/conversations/:id/messages': apiError(500, 'internal.error'),
    'POST /api/conversations/:id/read': { status: 204 },
  } as Parameters<typeof mockApi>[0])
  return renderApp(path)
}

const field = () => screen.findByLabelText<HTMLTextAreaElement>(/^Nachricht an/)

describe.each([
  ['a chat not begun yet', '/chat'],
  ['a channel both read', '/c/c-1'],
])('an unsent text in %s', (_, path) => {
  test('is not shown to the next person who signs in', async () => {
    const { user } = await app('user-anna', path)
    await user.type(await field(), 'Kündigung vorbereiten')
    cleanup()
    await app('user-ben', path)
    expect(await field()).toHaveValue('')
  })

  test('is still there when the same person comes back to it', async () => {
    const { user, router } = await app('user-anna', path)
    await user.type(await field(), 'Noch nicht fertig')
    await act(() => router.navigate({ to: '/spaces' }))
    await screen.findByRole('heading', { level: 1, name: /Bereiche/ })
    await act(() => router.navigate({ to: path }))
    expect(await field()).toHaveValue('Noch nicht fertig')
  })

  test('outlives a session that ended, for the same person', async () => {
    const { user, queryClient } = await app('user-anna', path)
    await user.type(await field(), 'Noch nicht fertig')
    act(() => queryClient.setQueryData(meQuery.queryKey, null))
    cleanup()
    await app('user-anna', path)
    expect(await field()).toHaveValue('Noch nicht fertig')
  })
})

test('a message that did not get out is not offered to the next person', async () => {
  const { user } = await app('user-anna', '/c/c-1')
  await user.type(await field(), 'Nur von Anna{Enter}')
  await screen.findByRole('button', { name: 'Verwerfen' })
  cleanup()
  await app('user-ben', '/c/c-1')
  await field()
  await waitFor(() => expect(screen.queryByText('Nur von Anna')).toBeNull())
  expect(screen.queryByRole('button', { name: 'Verwerfen' })).toBeNull()
})
