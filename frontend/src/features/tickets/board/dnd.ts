import type { KeyboardCoordinateGetter } from '@dnd-kit/core'
import type { TicketSummary } from '@/lib/api'
import type { NextTo } from './placing'

/** What a card carries while it is dragged. */
export interface CardData {
  ticket: TicketSummary
}

/** Where the focus goes once a card moved by keyboard or menu shows in its column
 *  (the card is drawn anew there): its grip or its menu button. */
export interface CardFocus {
  ticketId: string
  statusId: string
  on: 'grip' | 'menu'
}

export type MoveCard = (
  ticket: TicketSummary,
  statusId: string,
  on?: CardFocus['on'],
  next?: NextTo,
) => void

/** The keyboard way across "my board": with a card picked up (Space or Enter), Left and
 *  Right move it to the neighbouring column; Up and Down do nothing (its columns have a
 *  fixed order). A space's board: `placing.boardCoordinates`. */
export const columnCoordinates: KeyboardCoordinateGetter = (
  event,
  { currentCoordinates, context },
) => {
  const step = event.code === 'ArrowRight' ? 1 : event.code === 'ArrowLeft' ? -1 : 0
  if (step === 0) return undefined
  event.preventDefault()
  const { droppableRects, over, collisionRect } = context
  if (!collisionRect) return undefined
  const columns = [...droppableRects.entries()].sort(([, a], [, b]) => a.left - b.left)
  const here = columns.findIndex(([id]) => id === over?.id)
  const next = columns[here + step]
  if (here < 0 || !next) return undefined
  const [, rect] = next
  return {
    x: currentCoordinates.x + (rect.left + 8 - collisionRect.left),
    y: currentCoordinates.y + (rect.top + 40 - collisionRect.top),
  }
}
