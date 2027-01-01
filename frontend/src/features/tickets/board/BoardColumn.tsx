import { useDroppable } from '@dnd-kit/core'
import { Plus } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import type { BoardColumn as Column, Schemas } from '@/lib/api'
import { MoreFailed } from '@/features/shared/states'
import { cn } from '@/lib/utils'
import { CATEGORY_DOT } from '../display'
import { BoardCard } from './BoardCard'
import { ColumnMenu } from './ColumnMenu'
import type { CardFocus, MoveCard } from './dnd'
import type { NextTo } from './placing'
import { type BoardFilters, useColumnMore } from './queries'

/** A status as a column: its name and how many tickets it holds, its cards in the order
 *  the server gives (priority, due day, number, or as people laid them), and more on
 *  request. A drop target; `mark` shows where beside a card the dragged one would go. */
export function BoardColumn({
  spaceId,
  column,
  statuses,
  filters,
  movable,
  onMove,
  mark,
  focus,
  onFocused,
  onCreate,
}: {
  spaceId: string
  column: Column
  statuses: Schemas['StatusRef'][]
  filters: BoardFilters
  movable: boolean
  onMove: MoveCard
  mark?: NextTo
  focus: CardFocus | null
  onFocused: () => void
  /** Starts a new ticket in this column; absent without the right. */
  onCreate?: () => void
}) {
  const { t } = useTranslation()
  const { setNodeRef, isOver } = useDroppable({ id: column.status.id })
  const [wanted, setWanted] = useState(false)
  const more = useColumnMore(spaceId, column.status.id, filters, column.next_cursor, wanted)
  const shown = column.items.map((item) => item.id)
  const cards = [...column.items, ...more.items.filter((item) => !shown.includes(item.id))]
  const headingId = `column-${column.status.id}`
  return (
    <section
      ref={setNodeRef}
      aria-labelledby={headingId}
      className={cn(
        'flex min-w-64 max-w-lg md:min-w-48 flex-1 basis-0 flex-col gap-2 rounded-lg bg-muted/50 p-2',
        isOver && 'ring-2 ring-ring',
      )}
    >
      <div className="flex min-h-7 items-center gap-1">
        <h3
          id={headingId}
          className="flex min-w-0 flex-1 items-center gap-2 px-1 text-sm font-semibold"
        >
          <span
            aria-hidden
            className={cn('size-2 rounded-full', CATEGORY_DOT[column.status.category])}
          />
          <span className="truncate">{column.status.name}</span>
          <span className="ml-auto text-xs font-normal text-muted-foreground tabular-nums">
            <span aria-hidden>{column.count}</span>
            <span className="sr-only"> {t('tickets.board.count', { count: column.count })}</span>
          </span>
        </h3>
        {movable && column.ordered && <ColumnMenu spaceId={spaceId} status={column.status} />}
        {onCreate && (
          <Button
            size="icon-xs"
            variant="ghost"
            aria-label={t('tickets.board.createHere', { status: column.status.name })}
            onClick={onCreate}
          >
            <Plus aria-hidden />
          </Button>
        )}
      </div>
      <ul className="flex min-h-16 flex-col gap-2">
        {cards.map((ticket, at) => (
          <li key={ticket.id} className="relative">
            {mark?.id === ticket.id && (
              <span
                aria-hidden
                className={cn(
                  'pointer-events-none absolute inset-x-0 z-20 h-0.5 rounded-full bg-primary',
                  mark.side === 'before' ? '-top-[5px]' : '-bottom-[5px]',
                )}
              />
            )}
            <BoardCard
              ticket={ticket}
              statuses={statuses}
              movable={movable}
              onMove={onMove}
              above={cards[at - 1]}
              below={cards[at + 1]}
              focus={
                focus?.ticketId === ticket.id && focus.statusId === ticket.status.id
                  ? focus.on
                  : undefined
              }
              onFocused={onFocused}
            />
          </li>
        ))}
        {cards.length === 0 && (
          <li className="rounded-md border border-dashed p-3 text-center text-xs text-muted-foreground">
            {t('tickets.board.emptyColumn')}
          </li>
        )}
      </ul>
      <MoreFailed error={more.error} />
      {cards.length < column.count && more.hasMore && (
        <Button
          variant="ghost"
          size="sm"
          disabled={more.loading}
          onClick={() => (wanted ? more.loadMore() : setWanted(true))}
        >
          {more.loading ? t('states.loadingMore') : t('actions.loadMore')}
        </Button>
      )}
    </section>
  )
}
