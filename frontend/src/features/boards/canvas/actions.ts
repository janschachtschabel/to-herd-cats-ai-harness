import { clearPlace, freePlace, overlap, type Box } from './geometry'
import {
  insideOf,
  keepsShape,
  place,
  PLACE_MAX,
  size,
  SIZE,
  type Item,
  type NewItem,
} from './items'
import type { Edit } from './store'

type Items = ReadonlyMap<string, Item>
type Line = [string, Edit]

const SIZES = {
  note: { w: 200, h: 200 },
  text: { w: 260, h: 70 },
  frame: { w: 640, h: 440 },
  sticker: { w: 96, h: 96 },
}
export type Tool = Exclude<keyof typeof SIZES, 'sticker'>
/** Smaller there is nothing left to take hold of. */
export const LEAST = 40

const layer = (items: Items, frame: boolean) =>
  [...items.values()].filter((i) => i.kind !== 'connection' && (i.kind === 'frame') === frame)
const within = (z: number) => Math.min(Math.max(z, -PLACE_MAX), PLACE_MAX)

/** A new thing around a point, above the others of its kind; `beside`: rather next to the
 *  point than over something. */
export function newItem(
  items: Items,
  id: string,
  kind: keyof typeof SIZES | 'image',
  around: { x: number; y: number },
  beside = false,
  /** A picture's own size. */
  box = kind === 'image' ? SIZES.note : SIZES[kind],
) {
  const { w, h } = box
  const wanted: Box = { x: around.x - w / 2, y: around.y - h / 2, w, h }
  const { x, y } = (beside && kind !== 'frame' ? clearPlace : freePlace)(wanted, items.values())
  const top = Math.max(-1, ...layer(items, kind === 'frame').map((i) => i.z))
  const item: NewItem = { id, kind, x: place(x), y: place(y), w, h, z: within(top + 1) }
  return kind === 'frame' ? { ...item, color: 'grey' as const } : item
}

/** Moves things by the keyboard, a frame with what lies in it. */
export function nudge(items: Items, ids: Iterable<string>, dx: number, dy: number): Line[] {
  const going = new Set<string>()
  for (const id of ids) {
    const item = items.get(id)
    if (!item || item.kind === 'connection') continue
    going.add(id)
    if (item.kind === 'frame')
      for (const inside of insideOf(item, [...items.values()])) going.add(inside.id)
  }
  return [...going].map((id) => {
    const { x, y } = items.get(id)!
    return [id, { op: 'change', patch: { x: place(x + dx), y: place(y + dy) } }]
  })
}

/** Makes things wider and higher, or narrower and lower, by the keyboard. */
export function stretch(items: Items, ids: Iterable<string>, dw: number, dh: number): Line[] {
  return [...ids].flatMap((id): Line[] => {
    const item = items.get(id)
    if (!item || item.kind === 'connection') return []
    let [w, h] = [Math.max(item.w + dw, LEAST), Math.max(item.h + dh, LEAST)]
    if (keepsShape(item)) {
      const [least, most] = [LEAST / Math.min(item.w, item.h), SIZE.max / Math.max(item.w, item.h)]
      const by = Math.min(Math.max(dw ? w / item.w : h / item.h, least), most)
      ;[w, h] = [item.w * by, item.h * by]
    }
    return [[id, { op: 'change', patch: { w: size(w), h: size(h) } }]]
  })
}

/** Where things lie once they are let go of. A note put onto others comes to lie on top of
 *  them, not under one where nobody finds it; a frame carries its things as they lay. */
export function dropped(items: Items, boxes: ReadonlyMap<string, Box>): Line[] {
  const lines = new Map<string, Partial<Box> & { z?: number }>()
  for (const [id, box] of boxes) {
    const item = items.get(id)
    if (!item) continue
    const to: Box = { x: place(box.x), y: place(box.y), w: size(box.w), h: size(box.h) }
    const names = (['x', 'y', 'w', 'h'] as const).filter((n) => to[n] !== item[n])
    lines.set(id, Object.fromEntries(names.map((n) => [n, to[n]])))
  }
  const carried = [...lines.keys()].some((id) => items.get(id)!.kind === 'frame')
  const others = layer(items, false).filter((i) => !lines.has(i.id))
  const hidden = [...lines].filter(([id, to]) => {
    const item = items.get(id)!
    const box = { ...item, ...to }
    return ('x' in to || 'y' in to) && others.some((o) => o.z >= item.z && overlap(box, o))
  })
  if (!carried && hidden.length > 0)
    for (const [id, edit] of reorder(items, lines.keys(), 'front'))
      if (edit.op === 'change') lines.set(id, { ...lines.get(id), z: edit.patch.z })
  return [...lines].map(([id, patch]) => [id, { op: 'change', patch }])
}

/** Lays things over or under all others of their layer, in the order they had. */
export function reorder(items: Items, ids: Iterable<string>, to: 'front' | 'back'): Line[] {
  const chosen = [...ids].flatMap((id) => items.get(id) ?? []).sort((a, b) => a.z - b.z)
  return [true, false].flatMap((frame) => {
    const moving = chosen.filter((i) => i.kind !== 'connection' && (i.kind === 'frame') === frame)
    const heights = layer(items, frame).map((i) => i.z)
    const start = to === 'front' ? Math.max(...heights) + 1 : Math.min(...heights) - moving.length
    return moving.map((i, n): Line => [i.id, { op: 'change', patch: { z: within(start + n) } }])
  })
}

/** Takes suggestions, and with a note the connections suggested at it once what is at
 *  their other end is no mere suggestion either. */
export function accepting(items: Items, ids: Iterable<string>): Line[] {
  const taken = new Set([...ids].filter((id) => items.get(id)?.suggested))
  const settled = (id: string | null) => taken.has(id!) || items.get(id!)?.suggested === false
  for (const { id, kind, suggested, source_id: a, target_id: b } of items.values())
    if (kind === 'connection' && suggested && (taken.has(a!) || taken.has(b!)))
      if (settled(a) && settled(b)) taken.add(id)
  return [...taken].map((id) => [id, { op: 'change', patch: { suggested: false } }])
}
