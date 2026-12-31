import { fireEvent, screen, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, makePage, makeSpace, mockApi, nodeOf, page } from '@/test/api'
import { renderApp } from '@/test/render'

const space = makeSpace({ id: 'space-1', name: 'Handbuch', kind: 'open', my_role: 'admin' })
const start = makePage({ space_id: space.id, title: 'Start', slug: 'start', path: 'start' })

/** Imports an archive through the dialog; the result it shows. */
async function imported(result: object) {
  mockApi({
    'GET /api/auth/me': makeMe([]),
    'GET /api/spaces': page([space]),
    'GET /api/spaces/:id': space,
    'GET /api/spaces/:id/pages/tree': page([nodeOf(start)]),
    'GET /api/spaces/:id/pages/by-path': start,
    'GET /api/tags': page([]),
    'GET /api/pages/:id/attachments': page([]),
    'POST /api/spaces/space-1/import': result,
  })
  const { user } = await renderApp('/spaces/space-1')
  await user.click(await screen.findByRole('button', { name: 'Aktionen für diesen Bereich' }))
  await user.click(await screen.findByRole('menuitem', { name: 'Importieren …' }))
  const dialog = await screen.findByRole('dialog', {
    name: 'Markdown, Obsidian oder OKF importieren',
  })
  // jsdom's File is not a body the test's fetch accepts: a Blob with a name stands in.
  const file = Object.assign(await new Response('zip').blob(), { name: 'wiki.zip' })
  const input = within(dialog).getByLabelText('ZIP-Datei')
  Object.defineProperty(input, 'files', { value: [file], configurable: true })
  fireEvent.change(input)
  await user.click(within(dialog).getByRole('button', { name: 'Importieren' }))
  return within(dialog).findByRole('status')
}

describe('the result of a Markdown import', () => {
  test('says how many pages and files arrived locked for AI', async () => {
    const status = await imported({ created: 3, attachments: 2, locked: 4, skipped: [] })
    expect(status).toHaveTextContent('3 Seiten angelegt.')
    expect(status).toHaveTextContent('4 davon sind für KI gesperrt, wie es im Archiv steht.')
  })

  test('names what a bundle in the Open Knowledge Format left out, in words', async () => {
    const skipped = [
      { path: 'log.md', reason: 'reserved' },
      { path: 'README.md', reason: 'outside_bundle' },
    ]
    const status = await imported({ created: 1, attachments: 0, locked: 0, skipped })
    expect(status).toHaveTextContent('Verzeichnis oder Protokoll des Pakets, keine Seite')
    expect(status).toHaveTextContent('außerhalb des Pakets')
  })

  test('says nothing about the lock when the archive named none', async () => {
    const status = await imported({ created: 1, attachments: 0, locked: 0, skipped: [] })
    expect(status).not.toHaveTextContent('gesperrt')
  })
})
