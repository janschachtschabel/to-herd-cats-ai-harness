import { useState } from 'react'
import type { TreeNode } from '@/lib/api'
import { ancestorsOf } from './tree'

const storeOf = (personId: string) => `herd.pages:${personId}`
/** So many folded pages are remembered a space, the latest. */
const REMEMBERED = 500

/** The folded pages by space, as stored: ids only. */
function stored(personId: string): Record<string, string[]> {
  try {
    const value: unknown = JSON.parse(localStorage.getItem(storeOf(personId)) ?? '{}')
    return value && typeof value === 'object' ? (value as Record<string, string[]>) : {}
  } catch {
    return {}
  }
}

function foldedIn(personId: string, spaceId: string): string[] {
  const ids: unknown = stored(personId)[spaceId]
  return Array.isArray(ids) ? ids.filter((id) => typeof id === 'string') : []
}

/** Which pages of a space a person folded, remembered in this browser. The page open now
 *  is always shown when it opens; folding it away afterwards is her choice. */
export function useFolding(
  personId: string,
  spaceId: string,
  nodes: readonly TreeNode[],
  activeId: string | undefined,
) {
  const [folded, setFolded] = useState<ReadonlySet<string>>(
    () => new Set(foldedIn(personId, spaceId)),
  )
  const [shown, setShown] = useState<string>()
  if (activeId && activeId !== shown) {
    setShown(activeId)
    const above = ancestorsOf(nodes, activeId).map((node) => node.id)
    if (above.some((id) => folded.has(id))) {
      setFolded(new Set([...folded].filter((id) => !above.includes(id))))
    }
  }
  const fold = (id: string, away: boolean) => {
    const change = (ids: Iterable<string>) => {
      const next = new Set(ids)
      next.delete(id)
      if (away) next.add(id)
      return next
    }
    setFolded(change)
    try {
      // Another tab may have stored since: its changes stay.
      const all = stored(personId)
      all[spaceId] = [...change(foldedIn(personId, spaceId))].slice(-REMEMBERED)
      localStorage.setItem(storeOf(personId), JSON.stringify(all))
    } catch {
      // Kept for this page only (storage full or switched off).
    }
  }
  return [folded, fold] as const
}
