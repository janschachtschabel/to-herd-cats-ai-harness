import type { Schemas, TreeNode } from '@/lib/api'
import { ancestorsOf, isMemory, siblingsOf } from '../tree'

export type Side = 'before' | 'into' | 'after'
/** The row under the pointer, and which part of it. */
export interface Over {
  id: string
  side: Side
}
/** A page's place: below which page (null: the top) and after how many others. */
export type Place = Required<Pick<Schemas['PageMove'], 'parent_id'>> & { position: number }

/** A row's edges mean beside it, its middle below it. `part`: 0 its top, 1 its end. */
export function sideAt(part: number): Side {
  if (part < 0.3) return 'before'
  return part > 0.7 ? 'after' : 'into'
}

/** Where a page stands now. */
export function placeOf(nodes: readonly TreeNode[], id: string): Place | null {
  const node = nodes.find((one) => one.id === id)
  if (!node) return null
  const known = nodes.some((one) => one.id === node.parent_id)
  const parentId = known ? (node.parent_id ?? null) : null
  return { parent_id: parentId, position: siblingsOf(nodes, parentId).indexOf(node) }
}

/** Where page `id` goes when it is let go over `over`; null where it may not go or stands
 *  already. `open`: the row's pages below are to be seen, so its lower edge is the place
 *  before the first of them. */
export function dropAt(
  nodes: readonly TreeNode[],
  id: string,
  over: Over,
  { open }: { open: boolean },
): Place | null {
  const dragged = nodes.find((node) => node.id === id)
  const target = nodes.find((node) => node.id === over.id)
  if (!dragged || !target || id === target.id) return null
  if (isMemory(dragged) || isMemory(target)) return null
  if (ancestorsOf(nodes, target.id).some((node) => node.id === id)) return null
  const place = placeBeside(nodes, id, target, over.side, open)
  const now = placeOf(nodes, id)
  const same = now?.parent_id === place.parent_id && now.position === place.position
  return same ? null : place
}

function placeBeside(
  nodes: readonly TreeNode[],
  id: string,
  target: TreeNode,
  side: Side,
  open: boolean,
): Place {
  if (side === 'into') {
    return { parent_id: target.id, position: siblingsOf(nodes, target.id, id).length }
  }
  if (side === 'after' && open) return { parent_id: target.id, position: 0 }
  const parentId = target.parent_id ?? null
  const at = siblingsOf(nodes, parentId, id).findIndex((node) => node.id === target.id)
  return { parent_id: parentId, position: side === 'before' ? at : at + 1 }
}

/** The address of the page one is on, after a page moved from `from` to `to`; null when
 *  it is not concerned. */
export function pathAfter(from: string, to: string, shown: string): string | null {
  if (from === to || (shown !== from && !shown.startsWith(`${from}/`))) return null
  return to + shown.slice(from.length)
}
