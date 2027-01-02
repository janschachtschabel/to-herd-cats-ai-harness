import { byPlace, insideOf, type Item } from './items'

const isFrame = (item: Item) => item.kind === 'frame'

/** Frames as one reads them: row by row, each from the left. What begins above the middle
 *  of a row's first frame belongs to that row, as nobody lays them out to the pixel. */
function inRows(frames: Item[]): Item[] {
  const left = [...frames].sort(byPlace)
  const rows: Item[] = []
  while (left.length > 0) {
    const first = left[0]!
    const row = left.filter((f) => f.y < first.y + first.h / 2)
    rows.push(...row.sort((a, b) => a.x - b.x || byPlace(a, b)))
    for (const frame of row) left.splice(left.indexOf(frame), 1)
  }
  return rows
}

/** Of two frames exactly upon each other one counts as the outer. */
const isLarger = (a: Item, b: Item) =>
  a.w * a.h > b.w * b.h || (a.w * a.h === b.w * b.h && a.id < b.id)

type Items = ReadonlyMap<string, Item>

/** The order they are played in: first those given a place, then the others as they lie. */
const inOrder = (frames: Item[]): Item[] => [
  ...frames.filter((f) => f.slide > 0).sort((a, b) => a.slide - b.slide || byPlace(a, b)),
  ...inRows(frames.filter((f) => f.slide === 0)),
]

/** What is played, and where it begins: all frames, those lying in another one with it;
 *  from the one she chose, or only those she chose if they are several. */
export function slides(items: Items, selected: Iterable<string>): { ids: string[]; start: number } {
  const all = [...items.values()]
  const frames = all.filter(isFrame)
  const chosen = [...selected].flatMap((id) => items.get(id) ?? []).filter(isFrame)
  const inner = new Set(
    frames.flatMap((f) => insideOf(f, frames).filter((g) => isLarger(f, g))).map((f) => f.id),
  )
  const played =
    chosen.length > 1 ? chosen : frames.filter((f) => !inner.has(f.id) || f === chosen[0])
  const ids = inOrder(played).map((f) => f.id)
  return { ids, start: chosen.length === 1 ? ids.indexOf(chosen[0]!.id) : 0 }
}

/** The number each frame has in the order; one alone needs none. */
export function numbers(items: Items): ReadonlyMap<string, number> {
  const { ids } = slides(items, [])
  return new Map(ids.length > 1 ? ids.map((id, i) => [id, i + 1]) : [])
}

type Placed = [string, { op: 'change'; patch: { slide: number } }]
const given = (items: Items, ids: string[], slide: (i: number) => number) =>
  ids.flatMap((id, i): Placed[] =>
    items.get(id)!.slide === slide(i) ? [] : [[id, { op: 'change', patch: { slide: slide(i) } }]],
  )

/** Plays one frame as the `to`-th; all keep the order they had around it. */
export function placeAt(items: Items, id: string, to: number): Placed[] {
  const order = slides(items, []).ids.filter((other) => other !== id)
  order.splice(to - 1, 0, id)
  return given(items, order, (i) => i + 1)
}

/** All frames again in the order in which they lie. */
export const asTheyLie = (items: Items): Placed[] =>
  given(
    items,
    [...items.values()].filter(isFrame).map((f) => f.id),
    () => 0,
  )

/** What is seen while a frame is shown: it, what lies in it, and the lines within. */
export function scene(items: Items, id: string): Map<string, Item> {
  const frame = items.get(id)
  if (!frame) return new Map()
  const all = [...items.values()]
  const shown = new Map([frame, ...insideOf(frame, all)].map((i) => [i.id, i]))
  for (const item of all)
    if (item.kind === 'connection' && shown.has(item.source_id!) && shown.has(item.target_id!))
      shown.set(item.id, item)
  return shown
}
