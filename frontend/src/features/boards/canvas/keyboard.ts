import type { KeyboardEvent } from 'react'

const STEP = 10
const FAR = 50
const ARROWS: Record<string, [number, number]> = {
  ArrowLeft: [-1, 0],
  ArrowRight: [1, 0],
  ArrowUp: [0, -1],
  ArrowDown: [0, 1],
}

export interface Keys {
  edit: (id: string) => void
  toggle: (id: string) => void
  /** The bar with everything else for this thing. */
  bar: (id: string) => void
  move: (id: string, dx: number, dy: number) => void
  resize: (id: string, dw: number, dh: number) => void
  remove: (id: string) => void
  deselect: () => void
}

/** What the keys do on a thing that has the focus; a reader only selects. Keys pressed in
 *  a field or on a button within it are theirs. */
export function onBoardKey(event: KeyboardEvent<HTMLElement>, canEdit: boolean, keys: Keys) {
  const on = event.target as HTMLElement
  // A menu's keys come up to here although it lies elsewhere on the page.
  if (!event.currentTarget.contains(on)) return
  const id = on.matches('.react-flow__node, .react-flow__edge') ? on.dataset.id : undefined
  if (event.key === 'Escape') return keys.deselect()
  const control = event.ctrlKey || event.metaKey
  if (!id || (control && !(event.key in ARROWS))) return
  const act = (): boolean => {
    if (event.key === 'F10' && event.altKey) keys.bar(id)
    else if (event.altKey) return false
    else if (event.key === ' ') keys.toggle(id)
    else if (!canEdit) return false
    else if (event.key === 'Enter' || event.key === 'F2') keys.edit(id)
    else if (event.key === 'Delete' || event.key === 'Backspace') keys.remove(id)
    else if (event.key in ARROWS) {
      const [x, y] = ARROWS[event.key]!
      const far = event.shiftKey ? FAR : STEP
      if (control) keys.resize(id, x * far, y * far)
      else keys.move(id, x * far, y * far)
    } else return false
    return true
  }
  if (act()) event.preventDefault()
}
