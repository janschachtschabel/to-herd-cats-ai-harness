import { act, waitFor } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import type { TreeNode } from '@/lib/api'
import * as undoing from '@/lib/undo'
import { makePage, mockApi, page as pageOf } from '@/test/api'
import { renderWithRouter } from '@/test/withRouter'
import type { Place } from './treeDrop'
import { useDropPage } from './useDropPage'

const nodes: TreeNode[] = ['a', 'b', 'c'].map((id, at) => ({
  id,
  parent_id: null,
  title: id,
  slug: id,
  path: id,
  status: 'published',
  sort_order: at,
  tags: [],
  review_due: false,
  is_template: false,
}))

/** Drops page `c` below `a` against a server that keeps one page's state. */
async function dropped(onMove: (body: { parent_id: string | null }) => object = () => ({})) {
  let now = makePage({ id: 'c', path: 'c', title: 'c', version: 4 })
  const calls = mockApi({
    'GET /api/pages/:id': () => now,
    'POST /api/pages/:id/move': ({ body }: { body: unknown }) => {
      const asked = body as { parent_id: string | null }
      now = { ...now, ...asked, version: now.version + 1, ...onMove(asked) }
      return now
    },
    'GET /api/spaces/:id/pages/tree': pageOf([]),
  })
  const offered = vi.spyOn(undoing, 'notifyWithUndo').mockImplementation(() => undefined)
  let drop: (ask: { id: string; place: Place }) => Promise<void> = () => Promise.reject()
  function Tree() {
    const move = useDropPage('space-1', nodes)
    drop = (ask) => move.mutateAsync(ask) as Promise<void>
    return null
  }
  await renderWithRouter(<Tree />)
  await act(() => drop({ id: 'c', place: { parent_id: 'a', position: 0 } }))
  await waitFor(() => expect(offered).toHaveBeenCalledOnce())
  return {
    notice: offered.mock.calls[0]![1],
    calls,
    meanwhile: (change: object) => (now = { ...now, ...change, version: now.version + 1 }),
  }
}

test('undo does not take back what somebody else did with the page since', async () => {
  const { notice, calls, meanwhile } = await dropped()
  meanwhile({ parent_id: 'b' }) // another person puts it below b: version 6
  await act(() => notice.undo().catch(() => undefined))
  const sent = calls.find('POST', '/api/pages/c/move').map((call) => call.body)
  // At the version this person's own move made (5): the server then answers 409.
  for (const body of sent.slice(1)) expect(body).toMatchObject({ version: 5 })
})

test('a page locked for AI by where it was let go: the notice says so', async () => {
  const { notice } = await dropped(() => ({ no_ai: true }))
  expect(notice.text).toMatch(/für KI gesperrt/)
  expect(notice.undone).toMatch(/Sperre für KI bleibt/)
})
