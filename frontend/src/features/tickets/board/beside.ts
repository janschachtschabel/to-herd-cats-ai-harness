import { createContext, use } from 'react'

/** From here on there is room for a ticket beside the board (Tailwind's `xl`). */
const ROOM = '(min-width: 1280px)'

export const hasRoomBeside = () =>
  typeof window !== 'undefined' && window.matchMedia?.(ROOM).matches === true

/** The ticket open beside the board, and how a card opens its own there. Without it (any
 *  other list) a card's link leads to the ticket's page. */
export interface Beside {
  number: number | undefined
  open: (number: number) => void
}

export const BesideContext = createContext<Beside | null>(null)

export const useBeside = () => use(BesideContext)

/** The link of a ticket's card: what takes the focus back once the ticket is closed. */
export const cardLinkId = (number: number) => `card-link-${number}`
