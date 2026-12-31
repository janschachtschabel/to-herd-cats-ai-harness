import { useQuery } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'
import { useEffect, useEffectEvent, useState, useSyncExternalStore } from 'react'
import { useTranslation } from 'react-i18next'
import { useWiki } from '@/features/wiki/WikiContext'
import { notify } from '@/lib/notify'
import { boardKeys } from '../keys'
import { enter, syncFor } from './syncs'

/** What lies on a board, kept up to date: `board.changed` makes the query stale, and it
 *  then reads only what is new. */
export function useBoardItems(boardId: string, title: string) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { space } = useWiki()
  const [sync] = useState(() => syncFor(boardId))
  // As they are when she leaves: this outlasts the page.
  const onStuck = useEffectEvent(() => {
    const params = { spaceId: space.id, boardId }
    notify({
      id: `board-stuck-${boardId}`,
      text: t('boards.stuck', { title }),
      tone: 'error',
      action: {
        label: t('boards.open'),
        run: () => void navigate({ to: '/spaces/$spaceId/whiteboards/$boardId', params }),
      },
    })
  })
  useEffect(() => enter(boardId, sync, onStuck), [boardId, sync])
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
