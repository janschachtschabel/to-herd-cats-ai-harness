import {
  DndContext,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
  type Active,
  type Announcements,
  type DragEndEvent,
  type DragMoveEvent,
  type Over,
} from '@dnd-kit/core'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import type { Board } from '@/lib/api'
import { BoardColumn } from './BoardColumn'
import type { CardData, CardFocus, MoveCard } from './dnd'
import {
  boardCollision,
  boardCoordinates,
  dropOf,
  standsThere,
  type Drop,
  type NextTo,
} from './placing'
import type { BoardFilters } from './queries'

/** The board's columns, and dragging cards between and within them. */
export function BoardColumns({
  spaceId,
  board,
  filters,
  movable,
  onMove,
  onStart,
  focus,
  onFocused,
  onCreate,
}: {
  spaceId: string
  board: Board
  filters: BoardFilters
  movable: boolean
  onMove: MoveCard
  /** A card was picked up: what the last move said no longer matters. */
  onStart: () => void
  focus: CardFocus | null
  onFocused: () => void
  /** Starts a new ticket in a status; absent without the right. */
  onCreate?: (statusId: string) => void
}) {
  const { t } = useTranslation()
  const [mark, setMark] = useState<NextTo | undefined>()
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 6 } }),
    useSensor(KeyboardSensor, { coordinateGetter: boardCoordinates }),
  )

  const moveOf = (event: DragMoveEvent | DragEndEvent): Drop | null => {
    const drop = dropOf(event)
    const column = board.columns.find(({ status }) => status.id === drop?.statusId)
    return drop && !standsThere(drop, column?.items ?? []) ? drop : null
  }
  const onDragMove = (event: DragMoveEvent) => {
    const next = moveOf(event)?.next
    setMark((was) => (was?.id === next?.id && was?.side === next?.side ? was : next))
  }
  const onDragEnd = (event: DragEndEvent) => {
    setMark(undefined)
    const drop = moveOf(event)
    const on = event.activatorEvent instanceof KeyboardEvent ? 'grip' : undefined
    if (drop) onMove(drop.ticket, drop.statusId, on, drop.next)
  }

  const ticketOf = (part: Active | Over | null) =>
    (part?.data.current as CardData | undefined)?.ticket
  /** "over", "end": the words for the column, the card whose place it takes, or its own. */
  const say = (what: 'over' | 'end', active: Active, over: Over) => {
    const key = ticketOf(active)?.key ?? ''
    const beside = ticketOf(over)
    if (beside && beside.id === ticketOf(active)?.id) return t('tickets.board.dnd.home', { key })
    const id = beside?.status.id ?? over.id
    const status = board.columns.find((c) => c.status.id === id)?.status.name ?? ''
    return beside
      ? t(`tickets.board.dnd.${what}Card`, { key, other: beside.key, status })
      : t(`tickets.board.dnd.${what}`, { key, status })
  }
  const keyOf = (active: Active) => ({ key: ticketOf(active)?.key ?? '' })
  const announcements: Announcements = {
    onDragStart: ({ active }) => t('tickets.board.dnd.start', keyOf(active)),
    onDragOver: ({ active, over }) =>
      over ? say('over', active, over) : t('tickets.board.dnd.outside', keyOf(active)),
    onDragEnd: ({ active, over }) =>
      over ? say('end', active, over) : t('tickets.board.dnd.cancel', keyOf(active)),
    onDragCancel: ({ active }) => t('tickets.board.dnd.cancel', keyOf(active)),
  }

  return (
    <DndContext
      sensors={sensors}
      collisionDetection={boardCollision}
      onDragStart={onStart}
      onDragMove={onDragMove}
      onDragEnd={onDragEnd}
      onDragCancel={() => setMark(undefined)}
      accessibility={{
        announcements,
        screenReaderInstructions: { draggable: t('tickets.board.dnd.instructions') },
      }}
    >
      <div
        className="relative -mx-1 flex gap-3 overflow-x-auto px-1 pb-3"
        role="group"
        aria-label={t('tickets.board.columns')}
      >
        {board.columns.map((column) => (
          <BoardColumn
            key={column.status.id}
            spaceId={spaceId}
            column={column}
            statuses={board.columns.map((c) => c.status)}
            filters={filters}
            movable={movable}
            onMove={onMove}
            mark={mark}
            focus={focus}
            onFocused={onFocused}
            onCreate={onCreate && (() => onCreate(column.status.id))}
          />
        ))}
      </div>
    </DndContext>
  )
}
