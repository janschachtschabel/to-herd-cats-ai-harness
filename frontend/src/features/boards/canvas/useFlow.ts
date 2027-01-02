import type { OnEdgesChange, OnNodesChange } from '@xyflow/react'
import { useCallback, useMemo, useRef, useState, type FocusEvent } from 'react'
import { dropped } from './actions'
import { toEdge, toNode, type BoardEdge, type BoardNode } from './flow'
import { readingOrder, type Box } from './geometry'
import { insideOf, type Item } from './items'
import type { BoardSync } from './sync'

type Boxes = ReadonlyMap<string, Box>
const NOTHING: Boxes = new Map()
const NONE: ReadonlyMap<string, number> = new Map()

/** The board as the canvas draws it: the items, what is selected, and where a thing is
 *  while it is being dragged or resized. Only the end of such a movement is an edit. */
export function useFlow(
  sync: BoardSync,
  items: ReadonlyMap<string, Item>,
  nameOf: Name,
  /** Shown at the frames; `nameOf` says them too, so a changed one is drawn anew. */
  numbers = NONE,
) {
  const [chosen, setSelected] = useState<ReadonlySet<string>>(new Set())
  // What somebody else took away is selected no more.
  const selected = useMemo(() => {
    const there = [...chosen].filter((id) => items.has(id))
    return there.length === chosen.size ? chosen : new Set(there)
  }, [chosen, items])
  const [moved, setMoved] = useState(NOTHING)
  const movedNow = useRef(NOTHING)
  const [order, setOrder] = useState(() => readingOrder(items.values()))
  const drawn = useRef(new Map<string, Drawn>())

  const { nodes, edges } = useMemo(() => {
    const [nodes, edges]: [BoardNode[], BoardEdge[]] = [[], []]
    const next = new Map<string, Drawn>()
    const rank = new Map(order.map((id, i) => [id, i]))
    for (const item of items.values()) {
      const [box, chosen] = [moved.get(item.id) ?? item, selected.has(item.id)]
      const name = nameOf(item, chosen)
      const last = drawn.current.get(item.id)
      const same =
        last?.item === item && last.box === box && last.chosen === chosen && last.name === name
      const entry: Drawn = same ? last : { item, box, chosen, name }
      if (item.kind === 'connection') edges.push((entry.edge ??= toEdge(item, chosen, name)))
      else
        nodes.push(
          (entry.node ??= toNode(item, box, chosen, name, box !== item, numbers.get(item.id))),
        )
      next.set(item.id, entry)
    }
    drawn.current = next
    nodes.sort((a, b) => (rank.get(a.id) ?? Infinity) - (rank.get(b.id) ?? Infinity) || 0)
    return { nodes, edges }
  }, [items, moved, selected, order, nameOf, numbers])

  const move = useCallback((next: Boxes) => {
    movedNow.current = next
    setMoved(next)
  }, [])

  /** What was moved is stored where it lies now. */
  const drop = useCallback(() => {
    const boxes = movedNow.current
    move(NOTHING)
    // Not `items`: it would make this another function, and draw all notes, at each change.
    sync.edit(dropped(sync.snapshot().items, boxes))
  }, [move, sync])

  const select = useCallback(
    (changes: Iterable<{ type: string; id?: string; selected?: boolean }>) => {
      const chosen = [...changes].filter((c) => c.type === 'select')
      if (chosen.length === 0) return
      setSelected((old) => {
        const next = new Set(old)
        for (const { id, selected } of chosen) next[selected ? 'add' : 'delete'](id!)
        return next
      })
    },
    [],
  )

  const onNodesChange: OnNodesChange<BoardNode> = useCallback(
    (changes) => {
      select(changes)
      const next = new Map(movedNow.current)
      let ended = false
      for (const change of changes) {
        if (change.type !== 'position' && change.type !== 'dimensions') continue
        const item = items.get(change.id)
        if (!item) continue
        const box = next.get(item.id) ?? item
        if (change.type === 'dimensions') {
          if (change.resizing && change.dimensions)
            next.set(item.id, {
              ...at(box),
              w: change.dimensions.width,
              h: change.dimensions.height,
            })
        } else {
          if (change.position) next.set(item.id, { ...at(box), ...change.position })
          ended ||= change.dragging === false
          if (change.dragging === undefined) continue
          // What lies in a frame goes with it, by as much as the frame has moved.
          const to = next.get(item.id)
          if (item.kind === 'frame' && to)
            for (const inside of insideOf(item, [...items.values()]))
              if (!selected.has(inside.id))
                next.set(inside.id, {
                  ...at(inside),
                  x: inside.x + to.x - item.x,
                  y: inside.y + to.y - item.y,
                })
        }
      }
      if (next.size > 0) move(next)
      if (ended) drop()
    },
    [drop, items, move, select, selected],
  )
  const onEdgesChange: OnEdgesChange<BoardEdge> = select

  /** The order for the Tab key follows the board, but never under somebody's hands:
   *  moving an element of the page takes the focus from it. */
  const onBlur = (event: FocusEvent) => {
    if (!event.currentTarget.contains(event.relatedTarget)) setOrder(readingOrder(items.values()))
  }

  return { nodes, edges, selected, setSelected, onNodesChange, onEdgesChange, drop, onBlur }
}

/** How an item is read out; the same function as long as the words are the same. */
export type Name = (item: Item, selected: boolean) => string

interface Drawn {
  item: Item
  box: Box
  chosen: boolean
  name: string
  node?: BoardNode
  edge?: BoardEdge
}

const at = ({ x, y, w, h }: Box): Box => ({ x, y, w, h })
