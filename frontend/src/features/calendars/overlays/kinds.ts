import { useCallback, useState } from 'react'
import type { OverlayKind } from './place'

const STORE = 'herd.calendar.overlays'

function read(): Set<OverlayKind> {
  try {
    const stored: unknown = JSON.parse(localStorage.getItem(STORE) ?? '[]')
    return new Set(
      Array.isArray(stored)
        ? stored.filter((v): v is OverlayKind =>
            ['tickets', 'sprints', 'automations'].includes(v as string),
          )
        : [],
    )
  } catch {
    return new Set()
  }
}

/** The overlay kinds this browser switched off (all are on until one is), kept in
 *  this browser only, like hidden calendars. */
export function useHiddenOverlays() {
  const [hidden, setHidden] = useState(read)
  const toggle = useCallback((kind: OverlayKind) => {
    setHidden((before) => {
      const next = new Set(before)
      if (!next.delete(kind)) next.add(kind)
      try {
        localStorage.setItem(STORE, JSON.stringify([...next]))
      } catch {
        // Kept for this page only.
      }
      return next
    })
  }, [])
  return { hidden, toggle }
}
