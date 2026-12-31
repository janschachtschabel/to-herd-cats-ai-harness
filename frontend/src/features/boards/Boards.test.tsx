import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, page } from '@/test/api'
import { boardApi, makeBoard, makeListed } from '@/test/boards'
import { renderApp } from '@/test/render'

const LIST = '/spaces/space-1/whiteboards'
const MORE = { name: 'Weitere Aktionen für „Ideen fürs Sommerfest“' }
const NEW = { name: 'Neues Whiteboard' }

describe('the whiteboards of a space', () => {
  test('without board.use there is no tab', async () => {
    boardApi('editor', {}, makeMe([]))
    await renderApp('/spaces/space-1')
    const tabs = await screen.findByRole('navigation', { name: 'Ansichten des Bereichs' })
    expect(within(tabs).queryByRole('link', { name: 'Whiteboards' })).toBeNull()
  })

  test('a reader sees the boards and can neither make nor change one', async () => {
    boardApi('viewer', {
      'GET /api/spaces/:id/boards': page([makeListed({ no_ai: true, elements: 1 })]),
    })
    await renderApp(LIST)
    const card = (await screen.findByRole('link', { name: 'Ideen fürs Sommerfest' })).closest('li')!
    expect(card).toHaveTextContent('1 Element')
    expect(card).toHaveTextContent('Für KI gesperrt')
    const tabs = screen.getByRole('navigation', { name: 'Ansichten des Bereichs' })
    expect(within(tabs).getByRole('link', { name: 'Whiteboards' })).toHaveAttribute(
      'aria-current',
      'page',
    )
    expect(screen.queryByRole('button', NEW)).toBeNull()
    expect(screen.queryByRole('button', MORE)).toBeNull()
  })

  test('an editor makes one and lands on it', async () => {
    const mocked = boardApi('editor', {
      'GET /api/spaces/:id/boards': page([]),
      'POST /api/spaces/:id/boards': makeBoard(),
    })
    const { user, router } = await renderApp(LIST)
    await screen.findByText(/Noch kein Whiteboard/)
    await user.click(screen.getByRole('button', NEW))
    const dialog = await screen.findByRole('dialog', NEW)
    await user.type(within(dialog).getByLabelText('Titel'), 'Ideen fürs Sommerfest')
    await user.click(within(dialog).getByRole('button', { name: 'Anlegen' }))
    await waitFor(() => expect(router.state.location.pathname).toBe(`${LIST}/b-1`))
    expect(mocked.find('POST', '/api/spaces/space-1/boards')[0]!.body).toEqual({
      title: 'Ideen fürs Sommerfest',
    })
  })

  test('another person’s board is no editor’s to delete', async () => {
    boardApi('editor')
    const { user } = await renderApp(LIST)
    await user.click(await screen.findByRole('button', MORE))
    await screen.findByRole('menuitem', { name: 'Umbenennen …' })
    expect(screen.queryByRole('menuitem', { name: 'Löschen' })).toBeNull()
  })

  test('a moderator deletes any board, which can be undone', async () => {
    const mocked = boardApi('moderator', {
      'DELETE /api/boards/b-1': undefined,
      'POST /api/boards/b-1/restore': makeBoard({ version: 3 }),
    })
    const { user } = await renderApp(LIST)
    await user.click(await screen.findByRole('button', MORE))
    await user.click(await screen.findByRole('menuitem', { name: 'Löschen' }))
    await user.click(await screen.findByRole('button', { name: 'Rückgängig' }))
    await waitFor(() => expect(mocked.find('POST', '/api/boards/b-1/restore')).toHaveLength(1))
    expect(mocked.find('DELETE', '/api/boards/b-1')[0]!.query.get('version')).toBe('1')
  })

  test('one’s own board is deleted by an editor', async () => {
    const me = makeMe(['board.use'])
    boardApi(
      'editor',
      {
        'GET /api/spaces/:id/boards': page([
          makeListed({ created_by: { type: 'user', id: me.user.id } }),
        ]),
      },
      me,
    )
    const { user } = await renderApp(LIST)
    await user.click(await screen.findByRole('button', MORE))
    expect(await screen.findByRole('menuitem', { name: 'Löschen' })).toBeInTheDocument()
  })

  test('a board that is gone says so', async () => {
    boardApi('editor', { 'GET /api/boards/b-1': apiError(404, 'board.not_found') })
    await renderApp(`${LIST}/b-1`)
    expect(await screen.findByText(/Dieses Whiteboard gibt es nicht/)).toBeInTheDocument()
  })
})
