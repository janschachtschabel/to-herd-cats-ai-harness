import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, makeSpace, page } from '@/test/api'
import { boardApi, makeBoard, makeListed } from '@/test/boards'
import { renderApp } from '@/test/render'

const NEW = { name: 'Neues Whiteboard' }
const found = (space_id: string, space_name: string, more = {}) => ({
  ...makeListed({ id: `b-${space_id}`, space_id, ...more }),
  space_name,
})

describe('all whiteboards of one’s spaces', () => {
  test('the sidebar leads there only while whiteboards are on', async () => {
    boardApi('viewer')
    await renderApp('/my-board')
    const link = await screen.findByRole('link', { name: 'Whiteboards' })
    expect(link).toHaveAttribute('href', '/whiteboards')
  })

  test('switched off, the sidebar names none', async () => {
    boardApi('viewer', {}, makeMe([]))
    await renderApp('/my-board')
    await screen.findByRole('link', { name: 'Mein Board' })
    expect(screen.queryByRole('link', { name: 'Whiteboards' })).toBeNull()
  })

  test('every card says in which space it lies and opens it there', async () => {
    boardApi('viewer', {
      'GET /api/boards': page([found('space-1', 'Projekt Apfel', { no_ai: true })]),
    })
    await renderApp('/whiteboards')
    const link = await screen.findByRole('link', { name: 'Ideen fürs Sommerfest' })
    expect(link).toHaveAttribute('href', '/spaces/space-1/whiteboards/b-space-1')
    const card = link.closest('li')!
    expect(card).toHaveTextContent('Projekt Apfel')
    expect(card).toHaveTextContent('3 Elemente')
    expect(card).toHaveTextContent('Für KI gesperrt')
    // She may only look: nothing to make.
    expect(screen.queryByRole('button', NEW)).toBeNull()
  })

  test('a new one goes into the space chosen, among those where she may write', async () => {
    const spaces = [
      makeSpace({ id: 'space-1', name: 'Projekt Apfel', my_role: 'editor' }),
      makeSpace({ id: 'space-2', name: 'Nur lesen', my_role: 'viewer' }),
      makeSpace({ id: 'space-3', name: 'Vertrieb', my_role: 'moderator' }),
    ]
    const mocked = boardApi('editor', {
      'GET /api/spaces': page(spaces),
      'GET /api/spaces/:id': spaces[2],
      'GET /api/boards': page([]),
      'POST /api/spaces/:id/boards': makeBoard({ space_id: 'space-3' }),
    })
    const { user, router } = await renderApp('/whiteboards')
    await screen.findByText(/Noch kein Whiteboard/)
    await user.click(await screen.findByRole('button', NEW))
    const dialog = await screen.findByRole('dialog', NEW)
    const choice = within(dialog).getByLabelText('Bereich')
    expect(
      within(choice)
        .getAllByRole('option')
        .map((o) => o.textContent),
    ).toEqual(['Projekt Apfel', 'Vertrieb'])
    await user.selectOptions(choice, 'Vertrieb')
    await user.type(within(dialog).getByLabelText('Titel'), 'Messe')
    await user.click(within(dialog).getByRole('button', { name: 'Anlegen' }))
    await waitFor(() =>
      expect(router.state.location.pathname).toBe('/spaces/space-3/whiteboards/b-1'),
    )
    expect(mocked.find('POST', '/api/spaces/space-3/boards')[0]!.body).toEqual({ title: 'Messe' })
  })
})
