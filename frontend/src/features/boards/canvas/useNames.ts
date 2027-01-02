import { useCallback } from 'react'
import type { TFunction } from 'i18next'
import { useTranslation } from 'react-i18next'
import type { Item } from './items'

const LONGEST = 60

/** Who made a thing: oneself while it is not stored yet; somebody who is gone has no name,
 *  nor has another person's personal agent. */
export function authorName(t: TFunction, author: Item['author']): string {
  if (!author) return t('boards.canvas.you')
  if (author.name) return author.name
  return t(author.type === 'agent' ? 'boards.canvas.anAgent' : 'messaging.system.someone')
}

/** The words by which a thing on the board is known elsewhere: in a list, read out. */
export function useShortName() {
  const { t } = useTranslation()
  return useCallback(
    (item: Item | undefined) => {
      if (!item) return ''
      const words = item.text.replace(/\s+/g, ' ')
      if (!words) return t(`boards.canvas.empty.${item.kind}`)
      return words.length > LONGEST ? `${words.slice(0, LONGEST)}…` : words
    },
    [t],
  )
}

/** Everything the eye sees of a thing, in words. */
export function useNames(items: ReadonlyMap<string, Item>, numbers?: ReadonlyMap<string, number>) {
  const { t } = useTranslation()
  const short = useShortName()
  return useCallback(
    (item: Item, selected = false) => {
      const kind = t(`boards.canvas.kinds.${item.kind}`)
      const what =
        item.kind === 'connection'
          ? t('boards.canvas.fromTo', {
              from: short(items.get(item.source_id!)),
              to: short(items.get(item.target_id!)),
            })
          : item.text || short(item)
      const parts = [`${kind}: ${what}`]
      if (item.kind === 'connection' && item.text) parts.push(item.text)
      const number = numbers?.get(item.id)
      if (number) parts.push(t('boards.canvas.order.read', { at: number, of: numbers!.size }))
      for (const { symbol, count } of item.votes)
        parts.push(
          t('boards.canvas.votes.read', { what: t(`boards.canvas.votes.${symbol}`), count }),
        )
      if (item.suggested)
        parts.push(t('boards.canvas.suggestedBy', { name: authorName(t, item.author) }))
      if (selected) parts.push(t('boards.canvas.selected'))
      return parts.join(', ')
    },
    [items, numbers, short, t],
  )
}
