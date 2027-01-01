import { useEffect, useMemo, useRef, useState } from 'react'
import { type Beside, cardLinkId } from './beside'
import type { BoardSearch } from './search'

/** The ticket open beside the board, as the address has it. Opening the first one is a
 *  step of its own (Back closes it), another takes its place. Closed, also by Back, the
 *  focus returns to its card, else to the board's heading. */
export function useOpenTicket(
  search: BoardSearch,
  onSearch: (next: BoardSearch, step?: boolean) => void,
) {
  const { ticket } = search
  const heading = useRef<HTMLHeadingElement>(null)
  // Opened here by a card, not with the page: only then the focus follows.
  const [clicked, setClicked] = useState<number | undefined>()
  const was = useRef(ticket)
  useEffect(() => {
    const closed = ticket === undefined ? was.current : undefined
    was.current = ticket
    if (closed === undefined) return
    const card = document.getElementById(cardLinkId(closed))
    ;(card ?? heading.current)?.focus()
  }, [ticket])
  const beside = useMemo<Beside>(
    () => ({
      number: ticket,
      open: (number) => {
        setClicked(number)
        if (number !== ticket) onSearch({ ...search, ticket: number }, ticket === undefined)
      },
    }),
    [search, ticket, onSearch],
  )
  return {
    heading,
    beside,
    takesFocus: ticket !== undefined && clicked === ticket,
    close: () => onSearch({ ...search, ticket: undefined }),
  }
}
