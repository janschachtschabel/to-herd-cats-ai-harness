import { MarkerType, type Edge, type Node } from '@xyflow/react'
import type { Box } from './geometry'
import { PLACE_MAX, type Item, type ItemKind } from './items'

export type BoardNode = Node<{ item: Item; number?: number }, Exclude<ItemKind, 'connection'>>
export type BoardEdge = Edge<{ item: Item }, 'connection'>

/** Frames always lie below everything else, among each other by their own `z`. */
const BELOW = 2_000_001

export function toNode(
  item: Item,
  box: Box,
  selected: boolean,
  ariaLabel: string,
  moving = false,
  /** Its place when the frames are played. */
  number?: number,
): BoardNode {
  const { w: width, h: height } = box
  return {
    id: item.id,
    type: item.kind as BoardNode['type'],
    position: { x: box.x, y: box.y },
    width,
    height,
    // As known as if it had been measured: where its handles lie is kept with it.
    measured: { width, height },
    // What one is holding is over everything, a frame still under the notes.
    zIndex: (moving ? PLACE_MAX : item.z) - (item.kind === 'frame' ? BELOW : 0),
    selected,
    ariaLabel,
    data: { item, number },
  }
}

export const toEdge = (item: Item, selected: boolean, ariaLabel: string): BoardEdge => ({
  id: item.id,
  type: 'connection',
  source: item.source_id!,
  target: item.target_id!,
  selected,
  // A chosen one is over what it leads across.
  zIndex: selected ? PLACE_MAX : 0,
  ariaLabel,
  markerEnd: {
    type: MarkerType.ArrowClosed,
    width: 18,
    height: 18,
    color: 'var(--muted-foreground)',
  },
  interactionWidth: 24,
  data: { item },
})
