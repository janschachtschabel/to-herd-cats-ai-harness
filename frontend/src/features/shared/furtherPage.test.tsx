import { screen, waitFor, within } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { MemoryContext, useSidebarMemory } from '@/app/shell/groups/useMemory'
import { SpacesSection } from '@/app/shell/SidebarSpaces'
import { GroupsPage } from '@/features/admin/groups/GroupsPage'
import { ChatList } from '@/features/assistant/ChatList'
import { TeamSpaces } from '@/features/admin/groups/TeamSpaces'
import { LinkPicker } from '@/features/calendars/accounts/LinkPicker'
import { DirectoryCombobox } from '@/features/directory/DirectoryCombobox'
import { TeamPage } from '@/features/people/TeamPage'
import { BoardColumn } from '@/features/tickets/board/BoardColumn'
import type { BoardColumn as Column } from '@/lib/api'
import { apiError, makeEntry, makeMe, makeSpace, mockApi, type Call } from '@/test/api'
import { makeRemote } from '@/test/calendarSync'
import { renderWithRouter } from '@/test/withRouter'

// Audit 9: a further page that fails hides no list anywhere; the failure is said and
// asking again asks for that page alone.

function Spaces() {
  return (
    <MemoryContext value={useSidebarMemory('p-1')}>
      <SpacesSection />
    </MemoryContext>
  )
}

const noop = vi.fn()
const FAILED = /Auf dem Server ist ein Fehler aufgetreten/

const cases = [
  {
    name: 'the people of the team',
    path: '/api/people',
    ui: <TeamPage />,
    item: (name: string) => ({ id: name, name, position: '', photo_tag: null, teams: [] }),
    more: 'Mehr laden',
    again: 'Erneut versuchen',
  },
  {
    name: 'the spaces of a team',
    path: '/api/spaces',
    ui: (
      <TeamSpaces team={{ id: 'it', name: 'IT', description: null, is_team: true, version: 1 }} />
    ),
    item: (name: string) => makeSpace({ id: name, name }),
    more: 'Mehr laden',
    again: 'Erneut versuchen',
  },
  {
    name: 'the chats with the AI',
    path: '/api/assistant/chats',
    ui: <ChatList chatId={undefined} />,
    item: (title: string) => ({ id: title, title, created_at: '2026-12-25T10:00:00Z' }),
    more: 'Mehr laden',
    again: 'Erneut versuchen',
  },
  {
    name: 'the groups of the administration',
    path: '/api/admin/groups',
    ui: <GroupsPage />,
    item: (name: string) => ({ id: name, name, description: '', member_count: 1, version: 1 }),
    more: 'Mehr laden',
    again: 'Erneut versuchen',
  },
  {
    name: 'the spaces of the sidebar',
    path: '/api/spaces',
    ui: <Spaces />,
    item: (name: string) => makeSpace({ id: name, name }),
    more: 'Weitere Bereiche',
    again: 'Weitere Bereiche',
  },
  {
    name: 'the calendars at a provider',
    path: '/api/calendar/accounts/acc-1/remote-calendars',
    ui: <LinkPicker accountId="acc-1" open onOpenChange={noop} />,
    item: (name: string) => makeRemote({ remote_id: name, name }),
    more: 'Mehr laden',
    again: 'Erneut versuchen',
  },
]

test.each(cases)('$name stay when a further page fails', async (given) => {
  let failing = true
  const api = mockApi({
    'GET /api/auth/me': makeMe(['group.manage', 'calendar.sync']),
    'GET /api/teams': { items: [], next_cursor: null },
    [`GET ${given.path}`]: (call: Call) => {
      if (!call.query.get('cursor')) return { items: [given.item('Erste')], next_cursor: 'c-2' }
      if (failing) return apiError(500, 'internal')
      return { items: [given.item('Zweite')], next_cursor: null }
    },
  })
  const { user } = await renderWithRouter(given.ui)
  expect((await screen.findAllByText('Erste'))[0]).toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: given.more }))
  expect(await screen.findByRole('alert')).toHaveTextContent(FAILED)
  expect(screen.getAllByText('Erste')[0]).toBeInTheDocument()
  failing = false
  await user.click(screen.getByRole('button', { name: given.again }))
  expect((await screen.findAllByText('Zweite'))[0]).toBeInTheDocument()
  expect(screen.queryByRole('alert')).toBeNull()
  const cursors = api.find('GET', given.path).map((c) => c.query.get('cursor'))
  expect(cursors.filter((cursor) => cursor === null)).toHaveLength(1)
  expect(cursors.at(-1)).toBe('c-2')
})

test('the people found stay, and the rest can be asked for again', async () => {
  let failing = true
  mockApi({
    'GET /api/directory': (call: Call) =>
      !call.query.get('cursor')
        ? { items: [makeEntry({ id: 'u1', name: 'Anna' })], next_cursor: 'c-2' }
        : failing
          ? apiError(500, 'internal')
          : { items: [makeEntry({ id: 'u2', name: 'Ben' })], next_cursor: null },
  })
  const { user } = await renderWithRouter(
    <DirectoryCombobox
      control={{ id: 'who' }}
      selected={null}
      onSelect={noop}
      exclude={new Set()}
    />,
  )
  await user.click(screen.getByRole('combobox'))
  await screen.findByText('Anna')
  await user.click(screen.getByRole('button'))
  expect(await screen.findByRole('alert')).toBeInTheDocument()
  expect(screen.getByText('Anna')).toBeInTheDocument()
  failing = false
  await user.click(screen.getByRole('button'))
  expect(await screen.findByText('Ben')).toBeInTheDocument()
})

test('a column of the board says that more cards could not be loaded', async () => {
  mockApi({ 'GET /api/spaces/sp-1/board/st-1': apiError(500, 'internal') })
  const column = {
    status: { id: 'st-1', name: 'Offen', category: 'open' },
    count: 60,
    items: [],
    next_cursor: 'c-2',
  } as unknown as Column
  const { user } = await renderWithRouter(
    <BoardColumn
      spaceId="sp-1"
      column={column}
      statuses={[]}
      filters={{}}
      movable={false}
      onMove={noop}
      focus={null}
      onFocused={noop}
    />,
  )
  const region = await screen.findByRole('region')
  await user.click(within(region).getByRole('button', { name: 'Mehr laden' }))
  expect(await within(region).findByRole('alert')).toBeInTheDocument()
  await waitFor(() => expect(within(region).getByRole('button')).toBeEnabled())
})
