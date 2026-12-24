import { screen, waitFor } from '@testing-library/react'
import { expect, test } from 'vitest'
import { DriveSearchPage } from '@/features/drive/search/DriveSearchPage'
import { MessageList } from '@/features/mail/inbox/MessageList'
import { apiError, makeMe, mockApi, type Call } from '@/test/api'
import { makeDriveItem, makeDriveLink } from '@/test/drive'
import { makeListedMail } from '@/test/mail'
import { renderWithRouter } from '@/test/withRouter'
import { ItemList } from './ItemList'
import { useFolderChildren } from './queries'

// Audit 6: a further page that fails leaves the list shown and asks for that page
// alone again; a refetch would ask the provider for every page, each one counted.

const link = makeDriveLink({ id: 'l-1' })

function Folder() {
  return <ItemList listed={useFolderChildren('l-1', [])} />
}

const cases = [
  {
    name: 'a Drive folder',
    path: '/api/drive/links/l-1/children',
    ui: <Folder />,
    item: (name: string) => makeDriveItem({ name }),
  },
  {
    name: 'the Drive search',
    path: '/api/drive/search',
    ui: <DriveSearchPage q="Vertrag" onSearch={() => undefined} />,
    item: (name: string) => ({ file: makeDriveItem({ name }), link }),
  },
  {
    name: 'the inbox',
    path: '/api/mailboxes/box-1/messages',
    ui: <MessageList mailboxId="box-1" q="" selected={null} onOpen={() => undefined} />,
    item: (name: string) => makeListedMail({ remote_id: name, subject: name }),
  },
]

test.each(cases)('$name keeps its list when a further page fails', async (given) => {
  let failing = true
  const api = mockApi({
    'GET /api/auth/me': makeMe(['drive.connect', 'mail.connect']),
    [`GET ${given.path}`]: (call: Call) => {
      if (!call.query.get('cursor')) {
        return { items: [given.item('Erste')], next_cursor: 'c-2', truncated: false }
      }
      if (failing) return apiError(502, 'google.timeout')
      return { items: [given.item('Zweite')], next_cursor: null, truncated: false }
    },
  })
  const { user } = await renderWithRouter(given.ui)
  expect(await screen.findByText('Erste')).toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: /Mehr laden|Weitere laden/ }))
  const again = await screen.findByRole('button', { name: 'Erneut versuchen' })
  expect(screen.getByText('Erste')).toBeInTheDocument()
  failing = false
  await user.click(again)
  expect(await screen.findByText('Zweite')).toBeInTheDocument()
  expect(screen.getByText('Erste')).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Erneut versuchen' })).toBeNull()
  await waitFor(() =>
    expect(api.find('GET', given.path).map((c) => c.query.get('cursor'))).toEqual([
      null,
      'c-2',
      'c-2',
    ]),
  )
})
