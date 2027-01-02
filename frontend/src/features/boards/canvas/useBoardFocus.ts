import { useCallback, useEffect, useRef, type FocusEvent, type RefObject } from 'react'
import type { Item } from './items'

/** The focus on one thing, else on the board, never nowhere: also when somebody takes away
 *  the thing it is on. */
export function useBoardFocus(
  board: RefObject<HTMLElement | null>,
  items: ReadonlyMap<string, Item>,
) {
  const held = useRef<string>(undefined)
  const focus = useCallback(
    (id?: string) => {
      const before = document.activeElement
      requestAnimationFrame(() => {
        const now = document.activeElement
        // She went somewhere else meanwhile.
        if (now !== before && now !== document.body && board.current?.contains(now)) return
        const thing =
          id && board.current?.querySelector<HTMLElement>(`[data-id="${CSS.escape(id)}"]`)
        if (thing) thing.focus({ preventScroll: true })
        else if (document.activeElement === document.body)
          board.current?.focus({ preventScroll: true })
      })
    },
    [board],
  )
  useEffect(() => {
    if (!held.current || items.has(held.current)) return
    held.current = undefined
    focus()
  }, [focus, items])
  const onFocus = (event: FocusEvent) => (held.current = thingAt(event.target))
  return { focus, onFocus }
}

/** The uppermost thing at a place of the screen that an arrow can lead to, whatever arrow
 *  lies over it. */
export const thingUnder = (x: number, y: number): string | undefined =>
  document
    .elementsFromPoint(x, y)
    .map((element) => element.closest<HTMLElement>('.react-flow__node')?.dataset.id)
    .find(Boolean)

/** The id of the thing an element of the page belongs to. */
export function thingAt(element: Element | null): string | undefined {
  const thing = element?.closest<HTMLElement>(
    '.react-flow__node, .react-flow__edge, [data-connection]',
  )
  return thing?.dataset.id ?? thing?.dataset.connection
}
