import {
  pointerWithin,
  type ClientRect,
  type Collision,
  type CollisionDetection,
  type DragEndEvent,
  type DroppableContainer,
  type KeyboardCoordinateGetter,
} from '@dnd-kit/core'
import type { TicketSummary } from '@/lib/api'
import type { CardData } from './dnd'

/** Where a card goes: into a column, and there beside another card. Without `next` it
 *  only changes its status and stands where the column's order puts it. */
export interface Drop {
  ticket: TicketSummary
  statusId: string
  next?: NextTo
}

export interface NextTo {
  id: string
  side: 'before' | 'after'
}

/** A card is a drop target of its own beside its column (whose id is the status). */
export const spotId = (ticketId: string) => `card:${ticketId}`

/** How far a card stands inside its column: where the keyboard puts one on its head. */
const INSET = 8

const ticketOf = (container: { data: { current?: unknown } } | null | undefined) =>
  (container?.data.current as CardData | undefined)?.ticket

interface Spot {
  container: DroppableContainer
  rect: ClientRect
  ticket?: TicketSummary
}

function spotsOf(containers: DroppableContainer[], rects: Map<string | number, ClientRect>) {
  const spots: Spot[] = []
  for (const container of containers) {
    const rect = rects.get(container.id)
    if (rect) spots.push({ container, rect, ticket: ticketOf(container) })
  }
  return spots
}

const cardsIn = (spots: Spot[], statusId: string) =>
  spots
    .filter((spot) => spot.ticket?.status.id === statusId)
    .sort((a, b) => a.rect.top - b.rect.top)

/** What the dragged card is over. With a pointer: the card under it, its upper half
 *  "before" and its lower "after"; between two cards the nearer one; under the last card
 *  of its own column its end; else the column. With the keyboard, which puts the card
 *  exactly on a place (`boardCoordinates`): that place. */
export const boardCollision: CollisionDetection = (args) => {
  const { active, collisionRect, droppableRects, droppableContainers, pointerCoordinates } = args
  const spots = spotsOf(droppableContainers, droppableRects)
  const own = ticketOf(active)
  if (!pointerCoordinates) return byKeyboard(spots, collisionRect, own)
  const columnId = pointerWithin(args).find(({ id }) => !String(id).startsWith('card:'))?.id
  if (columnId === undefined) return []
  const cards = cardsIn(spots, String(columnId))
  const { y } = pointerCoordinates
  const first = cards[0]
  const last = cards.at(-1)
  const inList = first && last && y >= first.rect.top && y <= last.rect.bottom
  const toItsEnd = last && y > last.rect.bottom && own?.status.id === columnId
  if (!inList && !toItsEnd) return [{ id: columnId }]
  const away = ({ rect }: Spot) => Math.max(rect.top - y, y - rect.bottom, 0)
  const nearest = cards.reduce((best, card) => (away(card) < away(best) ? card : best))
  const side = y > nearest.rect.top + nearest.rect.height / 2 ? 'after' : 'before'
  return [{ id: nearest.container.id, data: { side } }]
}

function byKeyboard(spots: Spot[], at: ClientRect, own: TicketSummary | undefined): Collision[] {
  const away = ({ rect, ticket }: Spot) =>
    Math.hypot(rect.left + (ticket ? 0 : INSET) - at.left, rect.top - at.top)
  const [first, ...rest] = spots
  if (!first) return []
  const nearest = rest.reduce((best, spot) => (away(spot) < away(best) ? spot : best), first)
  const home = spots.find((spot) => spot.ticket && spot.ticket.id === own?.id)
  // Down its own column a card goes behind the one it reached, else in front of it.
  const down =
    nearest.ticket?.status.id === own?.status.id && home && nearest.rect.top > home.rect.top
  return [{ id: nearest.container.id, data: { side: down ? 'after' : 'before' } }]
}

/** A drag as a move; null where the card stays where it is or went nowhere. */
export function dropOf({
  active,
  over,
  collisions,
}: Pick<DragEndEvent, 'active' | 'over' | 'collisions'>): Drop | null {
  const ticket = ticketOf(active)
  if (!ticket || !over) return null
  const beside = ticketOf(over)
  if (!beside) {
    const statusId = String(over.id)
    return statusId === ticket.status.id ? null : { ticket, statusId }
  }
  if (beside.id === ticket.id) return null
  const side = collisions?.[0]?.data?.side === 'after' ? 'after' : 'before'
  return { ticket, statusId: beside.status.id, next: { id: beside.id, side } }
}

/** Whether the card already stands there in the column as shown. */
export function standsThere(drop: Drop, cards: TicketSummary[]): boolean {
  const at = cards.findIndex((card) => card.id === drop.ticket.id)
  if (at < 0 || !drop.next) return false
  return cards[drop.next.side === 'before' ? at + 1 : at - 1]?.id === drop.next.id
}

/** The keyboard way across the board, a card picked up with Space or Enter: Up and Down go
 *  from card to card, Left and Right to the head of the neighbouring column (in its own
 *  column: back to its place). */
export const boardCoordinates: KeyboardCoordinateGetter = (
  event,
  { currentCoordinates, context },
) => {
  const across = event.code === 'ArrowRight' ? 1 : event.code === 'ArrowLeft' ? -1 : 0
  const along = event.code === 'ArrowDown' ? 1 : event.code === 'ArrowUp' ? -1 : 0
  if (!across && !along) return undefined
  event.preventDefault()
  const { active, droppableContainers, droppableRects, over, collisionRect } = context
  const own = ticketOf(active)
  if (!collisionRect || !own) return undefined
  const spots = spotsOf(droppableContainers.getEnabled(), droppableRects)
  const columns = spots.filter((s) => !s.ticket).sort((a, b) => a.rect.left - b.rect.left)
  const columnId = ticketOf(over)?.status.id ?? over?.id ?? own.status.id
  const here = columns.findIndex(({ container }) => container.id === columnId)
  const column = columns[here + across]
  if (here < 0 || !column) return undefined
  const cards = cardsIn(spots, String(column.container.id))
  let target: Spot | undefined
  if (across) {
    target = cards.find(({ ticket }) => ticket?.id === own.id) ?? column
  } else {
    const stops = column.container.id === own.status.id ? cards : [column, ...cards]
    target = stops[stops.findIndex(({ container }) => container.id === over?.id) + along]
  }
  if (!target) return undefined
  const left = target.rect.left + (target.ticket ? 0 : INSET)
  return {
    x: currentCoordinates.x + (left - collisionRect.left),
    y: currentCoordinates.y + (target.rect.top - collisionRect.top),
  }
}
