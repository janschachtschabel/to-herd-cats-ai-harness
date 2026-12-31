import { byPlace, type Item } from './items'

export interface Box {
  x: number
  y: number
  w: number
  h: number
}
const middle = ({ x, y, w, h }: Box) => ({ x: x + w / 2, y: y + h / 2 })

/** Where the line from the box's middle to `to` leaves the box. */
function border(box: Box, to: { x: number; y: number }) {
  const from = middle(box)
  const [dx, dy] = [to.x - from.x, to.y - from.y]
  const reach = Math.min(
    dx === 0 ? Infinity : box.w / 2 / Math.abs(dx),
    dy === 0 ? Infinity : box.h / 2 / Math.abs(dy),
  )
  return reach === Infinity ? from : { x: from.x + dx * reach, y: from.y + dy * reach }
}

/** A connection runs between the sides that face each other. */
export function lineBetween(a: Box, b: Box) {
  const [start, end] = [border(a, middle(b)), border(b, middle(a))]
  return { start, end, half: { x: (start.x + end.x) / 2, y: (start.y + end.y) / 2 } }
}

const PADDING = 12
const LINE = 1.3
/** An average letter is about this wide, as a share of its size. */
const LETTER = 0.55

/** The largest size in which the words fit their box; past the smallest they scroll. */
export function fontSize(text: string, box: Pick<Box, 'w' | 'h'>): number {
  const [width, height] = [box.w - 2 * PADDING, box.h - 2 * PADDING]
  for (const size of [28, 24, 20, 18, 16, 14]) {
    const most = Math.max(1, Math.floor(width / (size * LETTER)))
    const longest = Math.max(...text.split(/\s+/).map((word) => word.length))
    const lines = text
      .split('\n')
      .reduce((n, line) => n + Math.max(1, Math.ceil(line.length / most)), 0)
    if (longest <= most && lines * size * LINE <= height) return size
  }
  return 12
}

const STEP = 24

/** `box`, moved on until it covers no other item's corner: a second note made at the
 *  same place does not hide the first. */
export function freePlace(box: Box, items: Iterable<Item>): Box {
  const taken = [...items].filter((i) => i.kind !== 'connection')
  let { x, y } = box
  while (taken.some((i) => Math.abs(i.x - x) < STEP / 2 && Math.abs(i.y - y) < STEP / 2)) {
    x += STEP
    y += STEP
  }
  return { ...box, x, y }
}

export const overlap = (a: Box, b: Box) =>
  a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y

const GAP = 24
const AROUND = [0, 1, -1].flatMap((dy) => [0, 1, -1].map((dx) => [dx, dy] as const))

/** `box` where it covers nothing: there, or next to it; on a full spot as `freePlace`. */
export function clearPlace(box: Box, items: Iterable<Item>): Box {
  const taken = [...items].filter((i) => i.kind !== 'connection' && i.kind !== 'frame')
  const spots = AROUND.map(([dx, dy]) => ({
    ...box,
    x: box.x + dx * (box.w + GAP),
    y: box.y + dy * (box.h + GAP),
  }))
  return spots.find((spot) => !taken.some((i) => overlap(spot, i))) ?? freePlace(box, taken)
}

/** The order for the keyboard: from the top, then from the left. */
export const readingOrder = (items: Iterable<Item>): string[] =>
  [...items]
    .filter((i) => i.kind !== 'connection')
    .sort(byPlace)
    .map((i) => i.id)
