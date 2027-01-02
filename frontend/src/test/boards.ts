import type { Board, ListedBoard } from '@/features/boards/queries'
import type { Me, Schemas } from '@/lib/api'
import { makeMe, makeSpace, mockApi, page } from './api'
import { shellRoutes } from './messaging'

export type Item = Schemas['BoardItemOut']

export function makeBoard(overrides: Partial<Board> = {}): Board {
  return {
    id: 'b-1',
    space_id: 'space-1',
    title: 'Ideen fürs Sommerfest',
    no_ai: false,
    created_by: { type: 'user', id: 'someone' },
    created_at: '2026-12-30T09:00:00Z',
    updated_at: '2026-12-30T10:00:00Z',
    version: 1,
    revision: 0,
    ...overrides,
  }
}

export function makeListed(overrides: Partial<ListedBoard> = {}): ListedBoard {
  return { ...makeBoard(), elements: 3, ...overrides }
}

/** The app around a space's whiteboards, `board.use` held unless told otherwise. */
export function boardApi(
  role: Schemas['SpaceOut']['my_role'],
  extra: Record<string, unknown> = {},
  me: Me = makeMe(['board.use']),
) {
  const space = makeSpace({ id: 'space-1', name: 'Projekt Apfel', my_role: role })
  return mockApi({
    ...shellRoutes(me, [space]),
    'GET /api/spaces/:id': space,
    'GET /api/spaces/:id/pages/tree': page([]),
    'GET /api/spaces/:id/boards': page([makeListed()]),
    'GET /api/boards/b-1': makeBoard(),
    'GET /api/boards/b-1/items': { items: [], revision: 0, more: false },
    ...extra,
  })
}

export function makeItem(overrides: Partial<Item> = {}): Item {
  return {
    id: 'item-1',
    kind: 'note',
    text: '',
    color: 'yellow',
    x: 0,
    y: 0,
    w: 200,
    h: 200,
    z: 0,
    slide: 0,
    source_id: null,
    target_id: null,
    votes: [],
    author: { type: 'user', id: 'someone', name: 'Anna' },
    suggested: false,
    deleted: false,
    version: 1,
    revision: 1,
    updated_at: '2026-12-30T10:00:00Z',
    ...overrides,
  }
}
