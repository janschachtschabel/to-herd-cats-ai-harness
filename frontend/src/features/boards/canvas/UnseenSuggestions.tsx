import { useReactFlow, useViewportStore } from '@xyflow/react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import type { Item } from './items'
import { FIT } from './types'

/** That something was suggested where one is not looking, and the way there. It stands
 *  before everything on the board, so the keyboard meets it first. */
export function UnseenSuggestions({
  items,
  hidden,
  onShown,
}: {
  items: ReadonlyMap<string, Item>
  /** While the bar for the selection has its place. */
  hidden: boolean
  onShown: (id: string) => void
}) {
  const { t } = useTranslation()
  const { fitView } = useReactFlow()
  // As one string: the view moves at every step of a drag, what lies outside seldom changes.
  const unseen = useViewportStore(({ transform: [x, y, zoom], width, height }) => {
    if (!width || !height) return '' // not measured yet
    const outside = (at: number, size: number, shift: number, room: number) => {
      const middle = (at + size / 2) * zoom + shift
      return middle < 0 || middle > room
    }
    return [...items.values()]
      .filter((i) => i.suggested && i.kind !== 'connection')
      .filter((i) => outside(i.x, i.w, x, width) || outside(i.y, i.h, y, height))
      .map((i) => i.id)
      .join(' ')
  })
  const ids = unseen ? unseen.split(' ') : []
  return (
    <div
      role="status"
      className="pointer-events-none absolute inset-x-2 top-3 z-10 flex justify-center"
    >
      {ids.length > 0 && !hidden && (
        <p className="pointer-events-auto rounded-lg border bg-popover px-3 py-1 text-sm text-popover-foreground shadow-sm">
          {t('boards.canvas.unseen.where')}{' '}
          <Button
            type="button"
            variant="link"
            size="sm"
            className="h-auto p-0"
            onClick={() => {
              void fitView({ nodes: ids.map((id) => ({ id })), ...FIT })
              onShown(ids[0]!)
            }}
          >
            {t('boards.canvas.unseen.show', { count: ids.length })}
          </Button>
        </p>
      )}
    </div>
  )
}
