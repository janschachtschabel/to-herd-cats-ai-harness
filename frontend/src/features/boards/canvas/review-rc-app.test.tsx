// RC-4: what she wrote last while the space, the board or the switch was taken from her.
import { act, screen, waitFor } from '@testing-library/react'
import { expect, test } from 'vitest'
import { apiError, makeMe, makeSpace } from '@/test/api'
import { boardApi, makeBoard, makeItem } from '@/test/boards'
import { renderApp } from '@/test/render'
import { leftOn } from './syncs'

const GONE = apiError(404, 'board.not_found')
test.each(['the board', 'the switch', 'the space'])(
  '%s goes while words are unsent',
  async (what) => {
    let gone = false
    const me = makeMe(['board.use'])
    const space = makeSpace({ id: 'space-1', name: 'Projekt Apfel', my_role: 'editor' })
    boardApi('editor', {
      'GET /api/auth/me': () => ({
        ...me,
        permissions: gone && what === 'the switch' ? [] : me.permissions,
      }),
      'GET /api/spaces/:id': () =>
        gone && what === 'the space' ? apiError(404, 'space.not_found') : space,
      'GET /api/boards/b-1': () => (gone ? GONE : makeBoard()),
      'GET /api/boards/b-1/items': () =>
        gone ? GONE : { items: [makeItem({ id: 'a', text: 'Alt' })], revision: 1, more: false },
      'POST /api/boards/b-1/changes': GONE,
    })
    const app = await renderApp('/spaces/space-1/whiteboards/b-1')
    await waitFor(() => expect(leftOn('b-1')?.snapshot().items.size).toBe(1), { timeout: 5000 })
    gone = true
    act(() => {
      const sync = leftOn('b-1')!
      sync.write(sync.snapshot().items.get('a')!, 'Meine lange Idee', 'Alt')
    })
    await act(async () => {
      await app.queryClient.invalidateQueries()
    })
    await waitFor(() => expect(screen.getByDisplayValue('Meine lange Idee')).toBeInTheDocument(), {
      timeout: 3000,
    })
  },
)
