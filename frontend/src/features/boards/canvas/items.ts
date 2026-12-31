import type { Schemas } from '@/lib/api'

/** What lies on a board, as the server tells it. */
export type Stored = Schemas['BoardItemOut']
export type ItemKind = Schemas['ItemKind']
export type ItemColor = Schemas['ItemColor']
export type NewItem = Schemas['ItemNew']

/** The fields a person changes, each on its own. */
export type Patch = Partial<
  Pick<Stored, 'text' | 'color' | 'x' | 'y' | 'w' | 'h' | 'z'> & { suggested: false }
>

/** An item as shown: `author` is null for one's own that is not stored yet. */
export type Item = Omit<Stored, 'author'> & { author: Stored['author'] | null }

export const COLORS: ItemColor[] = ['yellow', 'green', 'blue', 'pink', 'orange', 'grey']

// As in backend/app/modules/boards/item_models.py.
export const MAX_ELEMENTS = 1_000
export const MAX_CONNECTIONS = 2_000
export const PLACE_MAX = 1_000_000
export const SIZE = { min: 20, max: 20_000 }
export const textMax = (kind: ItemKind) => (hasLines(kind) ? 2_000 : 200)

/** Notes and free text have lines; a frame's name and a connection's words are one. */
export const hasLines = (kind: ItemKind) => kind === 'note' || kind === 'text'

/** The words as the server will store them (`item_schemas.fitting`), so that what comes
 *  back is known as one's own. */
export function fitting(kind: ItemKind, raw: string): string {
  const text = raw.normalize('NFC').replace(/\r\n?|[\u2028\u2029\u0085]/g, '\n')
  // eslint-disable-next-line no-control-regex
  const kept = text.replace(/[\u0000-\u0009\u000b-\u001f\u007f-\u009f]/g, (c) =>
    c === '\t' ? ' ' : '',
  )
  if (!hasLines(kind)) return kept.split(/\s+/).filter(Boolean).join(' ')
  return kept
    .replace(/[^\S\n]+$/gm, '')
    .replace(/\n{3,}/g, '\n\n')
    .trim()
}

const within = (value: number, min: number, max: number) =>
  Math.round(Math.min(Math.max(value, min), max))
export const place = (value: number) => within(value, -PLACE_MAX, PLACE_MAX)
export const size = (value: number) => within(value, SIZE.min, SIZE.max)

/** What lies in a frame follows from where it lies: its middle is inside (as
 *  `boards/arrange.py`). */
export function insideOf(frame: Item, items: Item[]): Item[] {
  return items.filter((item) => {
    if (item.kind === 'connection' || item.kind === 'frame') return false
    const [x, y] = [item.x + item.w / 2, item.y + item.h / 2]
    return x >= frame.x && x <= frame.x + frame.w && y >= frame.y && y <= frame.y + frame.h
  })
}

/** Reading order: from the top, then from the left. */
export const byPlace = (a: Item, b: Item) => a.y - b.y || a.x - b.x || a.id.localeCompare(b.id)
