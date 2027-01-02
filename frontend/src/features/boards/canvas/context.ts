import { createContext, useContext } from 'react'
import type { End, Item } from './items'
import type { VoteSymbol } from './votes'

/** What the things on a board need from it. */
export interface BoardContext {
  canEdit: boolean
  /** Whose words are being written. */
  editing: string | null
  startEditing: (id: string) => void
  /** `goBack`: she ended it from the keyboard, the focus stays with the item. */
  stopEditing: (goBack: boolean) => void
  write: (item: Item, text: string, from: string) => void
  /** Takes away free text left without words; `from`: what it said before she wrote. */
  drop: (item: Item, from: string) => void
  /** A suggestion of an AI member: taken, or taken away. */
  accept: (ids: string[]) => void
  remove: (ids: string[]) => void
  /** Gives an item the box it was pulled to. */
  resized: () => void
  /** Leads one end of a connection to another thing; to nothing: it stays. */
  lead: (id: string, end: End, to: string | undefined) => void
  /** Her own vote for an item: given, or taken back where she gave it. */
  vote: (item: Item, symbol: VoteSymbol) => void
  imageUrl: (id: string) => string
}

export const BoardContext = createContext<BoardContext | null>(null)

export function useBoardContext(): BoardContext {
  const board = useContext(BoardContext)
  if (!board) throw new Error('outside a board')
  return board
}
