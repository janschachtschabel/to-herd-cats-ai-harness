/** Query keys of the whiteboards. What lies on a board is under `items`; a live event
 *  names its board, so only that one is asked for its changes. */
export const boardKeys = {
  all: ['whiteboards'] as const,
  /** Across all of one's spaces. */
  overview: ['whiteboards', 'overview'] as const,
  lists: ['whiteboards', 'list'] as const,
  list: (spaceId: string) => ['whiteboards', 'list', spaceId] as const,
  board: (boardId: string) => ['whiteboards', 'board', boardId] as const,
  items: (boardId: string) => ['whiteboards', 'items', boardId] as const,
}

/** What `board.changed` makes stale: the overview, the space's list and that one board. */
export function boardEventKeys(
  spaceId: string | null,
  boardId: string | null,
): (readonly string[])[] {
  return [
    boardKeys.overview,
    spaceId ? boardKeys.list(spaceId) : boardKeys.lists,
    ...(boardId ? [boardKeys.board(boardId), boardKeys.items(boardId)] : []),
  ]
}
