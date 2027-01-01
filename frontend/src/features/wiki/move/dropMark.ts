import { createContext, useContext } from 'react'
import type { Over, Side } from './treeDrop'

const Mark = createContext<Over | null>(null)

/** Where the dragged page would go. */
export const DropMark = Mark.Provider

/** The part of page `id`'s row the dragged page would go to, if any. */
export function useDropMark(id: string): Side | null {
  const over = useContext(Mark)
  return over?.id === id ? over.side : null
}
