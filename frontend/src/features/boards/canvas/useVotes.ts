import { useCallback, useRef } from 'react'
import { useTranslation } from 'react-i18next'
import { errorMessage } from '@/lib/errors'
import type { Extras } from './extras'
import type { Item } from './items'
import type { BoardSync } from './sync'
import { isMine, type VoteSymbol } from './votes'

/** Gives her vote, or takes it back. It shows once the server has counted it. */
export function useVotes(sync: BoardSync, extras: Extras, say: (text: string | null) => void) {
  const { t } = useTranslation()
  const underWay = useRef(new Set<string>())
  return useCallback(
    async ({ id, version }: Item, symbol: VoteSymbol) => {
      const key = `${id} ${symbol}`
      if (underWay.current.has(key)) return
      underWay.current.add(key)
      say(null)
      try {
        if (version === 0) await sync.settled() // her own, not stored yet
        const item = sync.snapshot().items.get(id)
        if (item) sync.take((await extras.vote(id, symbol, !isMine(item, symbol))).items)
      } catch (error) {
        say(errorMessage(t, error))
      } finally {
        underWay.current.delete(key)
      }
    },
    [extras, say, sync, t],
  )
}
