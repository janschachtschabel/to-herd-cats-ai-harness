import { queryOptions, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { pagedQuery, usePaged } from '@/lib/paging'
import { boardKeys } from './keys'

export type Board = Schemas['WhiteboardOut']
export type ListedBoard = Schemas['BoardListed']

/** A space's boards, newest first. */
export const boardsQuery = (spaceId: string) =>
  pagedQuery(boardKeys.list(spaceId), async (cursor) =>
    unwrap(
      await api.GET('/api/spaces/{space_id}/boards', {
        params: { path: { space_id: spaceId }, query: { cursor, limit: 50 } },
      }),
    ),
  )

export function useBoards(spaceId: string) {
  return usePaged(boardsQuery(spaceId))
}

export const boardQuery = (boardId: string) =>
  queryOptions({
    queryKey: boardKeys.board(boardId),
    queryFn: async (): Promise<Board> =>
      unwrap(await api.GET('/api/boards/{board_id}', { params: { path: { board_id: boardId } } })),
  })

export function useBoard(boardId: string) {
  return useQuery(boardQuery(boardId))
}

export function useCreateBoard(spaceId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: Schemas['BoardCreate']) =>
      unwrap(
        await api.POST('/api/spaces/{space_id}/boards', {
          params: { path: { space_id: spaceId } },
          body,
        }),
      ),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: boardKeys.list(spaceId) }),
  })
}

/** Title and lock for AI at a version, deleting and taking a deletion back. */
export function useBoardMutations(board: Pick<Board, 'id' | 'space_id'>) {
  const queryClient = useQueryClient()
  const path = { board_id: board.id }
  const listStale = () =>
    void queryClient.invalidateQueries({ queryKey: boardKeys.list(board.space_id) })
  const update = useMutation({
    mutationFn: async (body: Schemas['BoardUpdate']) =>
      unwrap(await api.PATCH('/api/boards/{board_id}', { params: { path }, body })),
    onSuccess: (saved) => {
      queryClient.setQueryData(boardKeys.board(board.id), saved)
      listStale()
    },
  })
  const remove = useMutation({
    mutationFn: async (version: number) =>
      unwrap(await api.DELETE('/api/boards/{board_id}', { params: { path, query: { version } } })),
    onSettled: listStale,
  })
  const restore = useMutation({
    mutationFn: async () =>
      unwrap(await api.POST('/api/boards/{board_id}/restore', { params: { path } })),
    onSuccess: listStale,
  })
  return { update, remove, restore }
}
