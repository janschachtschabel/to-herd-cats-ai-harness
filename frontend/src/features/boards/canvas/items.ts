import type { Schemas } from '@/lib/api'

/** What lies on a board, as the server tells it. */
export type Stored = Schemas['BoardItemOut']
export type ItemKind = Schemas['ItemKind']
export type ItemColor = Schemas['ItemColor']
export type NewItem = Schemas['ItemNew']

/** The fields a person changes, each on its own. */
export type Patch = Partial<
  Pick<Stored, 'text' | 'color' | 'x' | 'y' | 'w' | 'h' | 'z' | 'slide'> & {
    suggested: false
    /** What a connection joins. */
    source_id: string
    target_id: string
  }
>
export const ENDS = ['source_id', 'target_id'] as const
export type End = (typeof ENDS)[number]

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
/** A sticker is its sign: there is nothing to write on it. */
export const hasWords = (kind: ItemKind) => kind !== 'sticker'
/** Pulled wider these grow higher too. */
export const keepsShape = ({ kind }: Pick<Stored, 'kind'>) => kind === 'image' || kind === 'sticker'

/** The words as the server will store them (`item_schemas.fitting`), so that what comes
 *  back is known as one's own. */
export function fitting(kind: ItemKind, raw: string): string {
  const text = raw.normalize('NFC').replace(/\r\n?|[\u2028\u2029\u0085]/g, '\n')
  const kept = text.replace(BIDI, '').replace(/(?!\n)\p{Cc}/gu, ' ')
  if (!hasLines(kind)) return kept.split(SPACE).filter(Boolean).join(' ')
  return kept
    .split('\n')
    .map((line) => line.replace(LINE_END, ''))
    .join('\n')
    .replace(/\n{3,}/g, '\n\n')
    .replace(AROUND, '')
}

// As `core/plain_text.py` and Python's own idea of white space, which unlike JavaScript's
// leaves U+FEFF alone. `words.samples.json` holds both sides to it.
const BIDI = /[\u202a-\u202e\u2066-\u2069\u200e\u200f\u061c]/g
const BLANK = ' \\u00a0\\u1680\\u2000-\\u200a\\u202f\\u205f\\u3000'
const SPACE = new RegExp(`[\\n${BLANK}]+`)
const LINE_END = new RegExp(`[${BLANK}]+$`)
const AROUND = new RegExp(`^[\\n${BLANK}]+|[\\n${BLANK}]+$`, 'g')

const within = (value: number, min: number, max: number) =>
  Math.round(Math.min(Math.max(value, min), max))
export const place = (value: number) => within(value, -PLACE_MAX, PLACE_MAX)
export const size = (value: number) => within(value, SIZE.min, SIZE.max)

/** What lies in a frame follows from where it lies: its middle is inside (as
 *  `boards/arrange.py`); another frame only as a whole. */
export function insideOf(frame: Item, items: Item[]): Item[] {
  return items.filter((item) => {
    if (item.kind === 'connection' || item.id === frame.id) return false
    if (item.kind === 'frame')
      return (
        item.x >= frame.x &&
        item.y >= frame.y &&
        item.x + item.w <= frame.x + frame.w &&
        item.y + item.h <= frame.y + frame.h
      )
    const [x, y] = [item.x + item.w / 2, item.y + item.h / 2]
    return x >= frame.x && x <= frame.x + frame.w && y >= frame.y && y <= frame.y + frame.h
  })
}

/** Reading order: from the top, then from the left. */
export const byPlace = (a: Item, b: Item) => a.y - b.y || a.x - b.x || a.id.localeCompare(b.id)
