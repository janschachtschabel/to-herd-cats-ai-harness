import { useQuery } from '@tanstack/react-query'
import { useEffect, useState, useSyncExternalStore } from 'react'
import { boardKeys } from '../keys'
import { enter, syncFor } from './syncs'

/** What lies on a board, kept up to date: `board.changed` makes the query stale, and it
 *  then reads only what is new. */
export function useBoardItems(boardId: string) {
  const [sync] = useState(() => syncFor(boardId))
  useEffect(() => enter(boardId, sync), [boardId, sync])
  const snapshot = useSyncExternalStore(sync.subscribe, sync.snapshot)
  const read = useQuery({
    queryKey: boardKeys.items(boardId),
    queryFn: async () => {
      await sync.pull()
      return true
    },
    staleTime: Infinity,
    gcTime: 0,
  })
  return { sync, snapshot, read }
}
