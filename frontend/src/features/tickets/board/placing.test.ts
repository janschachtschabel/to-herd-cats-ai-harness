import type { ClientRect } from '@dnd-kit/core'
import { describe, expect, test } from 'vitest'
import type { Board, TicketSummary } from '@/lib/api'
import { makeTicketSummary, STATUSES, statusRef } from '@/test/tickets'
import { boardCollision, boardCoordinates, dropOf, spotId, standsThere } from './placing'
import { moveCard } from './queries'

const [NEW, ACTIVE] = STATUSES.map((status) => statusRef(status)) as [
  TicketSummary['status'],
  TicketSummary['status'],
]
const one = makeTicketSummary({ number: 1, status: NEW })
const two = makeTicketSummary({ number: 2, status: NEW })
const three = makeTicketSummary({ number: 3, status: NEW })
const other = makeTicketSummary({ number: 9, status: ACTIVE })

const rect = (left: number, top: number, width: number, height: number): ClientRect => ({
  left,
  top,
  width,
  height,
  right: left + width,
  bottom: top + height,
})

// Two columns of 200 px side by side; cards of 80 px with 10 px between, from y = 50.
const spot = (ticket: TicketSummary, left: number, at: number) => ({
  id: spotId(ticket.id),
  data: { current: { ticket } },
  rect: rect(left + 8, 50 + at * 90, 184, 80),
})
const SPOTS = [
  { id: NEW.id, data: { current: undefined }, rect: rect(0, 0, 200, 600) },
  { id: ACTIVE.id, data: { current: undefined }, rect: rect(210, 0, 200, 600) },
  spot(one, 0, 0),
  spot(two, 0, 1),
  spot(three, 0, 2),
  spot(other, 210, 0),
]
const containers = SPOTS.map(({ id, data }) => ({ id, data, disabled: false }))
const rects = new Map(SPOTS.map((s) => [s.id, s.rect]))
const activeOf = (ticket: TicketSummary) => ({ id: ticket.id, data: { current: { ticket } } })

const at = (ticket: TicketSummary, x: number, y: number) =>
  boardCollision({
    active: activeOf(ticket),
    collisionRect: rect(x, y, 184, 80),
    droppableRects: rects,
    droppableContainers: containers,
    pointerCoordinates: { x, y },
  } as never)

describe('where a card dragged with the mouse would go', () => {
  test('over the upper half of a card: before it; over the lower: after it', () => {
    expect(at(three, 100, 60)).toEqual([{ id: spotId(one.id), data: { side: 'before' } }])
    expect(at(three, 100, 120)).toEqual([{ id: spotId(one.id), data: { side: 'after' } }])
  })

  test('between two cards: beside the nearer one', () => {
    expect(at(three, 100, 132)).toEqual([{ id: spotId(one.id), data: { side: 'after' } }])
  })

  test('below the cards: the end of its own column, the status alone in another', () => {
    expect(at(one, 100, 500)).toEqual([{ id: spotId(three.id), data: { side: 'after' } }])
    expect(at(one, 300, 500)).toEqual([{ id: ACTIVE.id }])
  })

  test("on a column's head the column, beside every column nothing", () => {
    expect(at(one, 300, 10)).toEqual([{ id: ACTIVE.id }])
    expect(at(one, 900, 10)).toEqual([])
  })
})

/** The card picked up with the keyboard and moved by these keys: where it is over. */
function walk(ticket: TicketSummary, ...keys: string[]) {
  const home = rects.get(spotId(ticket.id))!
  let now = home
  let hits = boardCollisionAt(ticket, now)
  for (const code of keys) {
    const over = SPOTS.find((s) => s.id === hits[0]?.id)
    const next = boardCoordinates(
      { code, preventDefault: () => undefined } as never,
      {
        currentCoordinates: { x: now.left, y: now.top },
        context: {
          active: activeOf(ticket),
          collisionRect: now,
          droppableRects: rects,
          droppableContainers: { getEnabled: () => containers },
          over: over && { ...over },
        },
      } as never,
    ) as { x: number; y: number } | undefined
    if (next) now = rect(next.x, next.y, home.width, home.height)
    hits = boardCollisionAt(ticket, now)
  }
  return hits[0]
}
const boardCollisionAt = (ticket: TicketSummary, now: ClientRect) =>
  boardCollision({
    active: activeOf(ticket),
    collisionRect: now,
    droppableRects: rects,
    droppableContainers: containers,
    pointerCoordinates: null,
  } as never)

describe('where a card moved with the keyboard would go', () => {
  test('down and up its own column past the next card', () => {
    expect(walk(one, 'ArrowDown')).toEqual({ id: spotId(two.id), data: { side: 'after' } })
    expect(walk(one, 'ArrowDown', 'ArrowDown')).toEqual({
      id: spotId(three.id),
      data: { side: 'after' },
    })
    expect(walk(three, 'ArrowUp')).toEqual({ id: spotId(two.id), data: { side: 'before' } })
    expect(walk(one, 'ArrowUp')?.id).toBe(spotId(one.id))
  })

  test('across to the head of the next column, from there to its cards, and home again', () => {
    expect(walk(two, 'ArrowRight')?.id).toBe(ACTIVE.id)
    expect(walk(two, 'ArrowRight', 'ArrowDown')).toEqual({
      id: spotId(other.id),
      data: { side: 'before' },
    })
    expect(walk(two, 'ArrowRight', 'ArrowLeft')?.id).toBe(spotId(two.id))
    expect(walk(two, 'ArrowLeft')?.id).toBe(spotId(two.id))
  })
})

describe('a finished drag', () => {
  const over = (id: string) => SPOTS.find((s) => s.id === id)
  const end = (ticket: TicketSummary, id: string | null, side?: 'before' | 'after') =>
    dropOf({
      active: activeOf(ticket),
      over: id && over(id),
      collisions: id ? [{ id, data: { side } }] : [],
    } as never)

  test('on another column changes the status alone', () => {
    expect(end(one, ACTIVE.id)).toEqual({ ticket: one, statusId: ACTIVE.id })
  })

  test('beside a card takes the place there, in whatever column', () => {
    expect(end(one, spotId(other.id), 'after')).toEqual({
      ticket: one,
      statusId: ACTIVE.id,
      next: { id: other.id, side: 'after' },
    })
  })

  test('on its own column, on itself or on nothing is no move', () => {
    expect(end(one, NEW.id)).toBeNull()
    expect(end(one, spotId(one.id), 'before')).toBeNull()
    expect(end(one, null)).toBeNull()
  })

  test('beside the card it already stands next to changes nothing', () => {
    const cards = [one, two, three]
    const beside = (next: TicketSummary, side: 'before' | 'after') =>
      standsThere({ ticket: two, statusId: NEW.id, next: { id: next.id, side } }, cards)
    expect(beside(one, 'after')).toBe(true)
    expect(beside(three, 'before')).toBe(true)
    expect(beside(one, 'before')).toBe(false)
    expect(beside(three, 'after')).toBe(false)
  })
})

describe('the board while a move is on its way', () => {
  const board: Board = {
    columns: [
      { status: NEW, count: 3, items: [one, two, three], next_cursor: null, ordered: false },
      { status: ACTIVE, count: 1, items: [other], next_cursor: null, ordered: false },
    ],
  }
  const shown = (next: Board) => next.columns.map((c) => c.items.map((item) => item.number))

  test('a new status puts the card on top of its column; the counts follow', () => {
    const moved = moveCard(board, one, ACTIVE.id)
    expect(shown(moved)).toEqual([
      [2, 3],
      [1, 9],
    ])
    expect(moved.columns.map((c) => c.count)).toEqual([2, 2])
    expect(moved.columns[1]!.items[0]!.status.id).toBe(ACTIVE.id)
  })

  test('a place puts it there, and the column is one ordered by hand', () => {
    const within = moveCard(board, one, NEW.id, { id: three.id, side: 'after' })
    expect(shown(within)[0]).toEqual([2, 3, 1])
    expect(within.columns[0]).toMatchObject({ count: 3, ordered: true })
    const across = moveCard(board, one, ACTIVE.id, { id: other.id, side: 'after' })
    expect(shown(across)).toEqual([
      [2, 3],
      [9, 1],
    ])
  })

  test('beside a card of a later page nothing is guessed', () => {
    expect(moveCard(board, one, ACTIVE.id, { id: 'elsewhere', side: 'before' })).toBe(board)
  })
})
