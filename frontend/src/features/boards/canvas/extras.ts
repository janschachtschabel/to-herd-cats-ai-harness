import { api, ApiError, unwrap, type Schemas } from '@/lib/api'
import { onceAdmitted } from '@/lib/rateLimit'
import type { NewItem } from './items'
import type { VoteSymbol } from './votes'

type Answer = Promise<Schemas['BoardItemsOut']>

/** What goes to the server beside a board's edits, each by itself and at once. */
export interface Extras {
  vote: (item_id: string, symbol: VoteSymbol, on: boolean) => Answer
  /** Everybody's votes go. */
  clearVotes: () => Answer
  upload: (item: NewItem, jpeg: Blob) => Answer
  imageUrl: (item_id: string) => string
}

export const extrasOf = (board_id: string): Extras => ({
  vote: async (item_id, symbol, on) => {
    const params = { path: { board_id, item_id, symbol } }
    const path = '/api/boards/{board_id}/items/{item_id}/votes/{symbol}'
    return unwrap(await (on ? api.PUT(path, { params }) : api.DELETE(path, { params })))
  },
  clearVotes: async () =>
    unwrap(await api.DELETE('/api/boards/{board_id}/votes', { params: { path: { board_id } } })),
  upload: ({ id, x = 0, y = 0, w = 200, h = 200, z = 0 }, jpeg) =>
    onceAdmitted(async () =>
      unwrap(
        await api.POST('/api/boards/{board_id}/images', {
          params: { path: { board_id }, query: { id, x, y, w, h, z } },
          body: jpeg as unknown as string,
          bodySerializer: (body: unknown) => body as BodyInit,
          headers: { 'Content-Type': 'image/jpeg' },
        }),
      ),
    ),
  imageUrl: (item_id) => `/api/boards/${board_id}/images/${item_id}`,
})

/** No answer came: whether it was stored, nobody knows. */
export const unanswered = (error: unknown) => !(error instanceof ApiError)
export const isThere = (error: unknown) =>
  error instanceof ApiError && error.code === 'board.item_exists'
