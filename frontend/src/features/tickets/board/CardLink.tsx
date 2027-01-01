import { Link } from '@tanstack/react-router'
import type { MouseEvent } from 'react'
import type { TicketSummary } from '@/lib/api'
import { cardLinkId, hasRoomBeside, useBeside } from './beside'

/** A card's key and title: the way to its ticket. On the board a plain click opens it
 *  beside the board where there is room; any other click is an ordinary link's. */
export function CardLink({ ticket }: { ticket: TicketSummary }) {
  const beside = useBeside()
  const onClick = (event: MouseEvent) => {
    const plain = !(event.metaKey || event.ctrlKey || event.shiftKey || event.altKey)
    if (!beside || !plain || event.button !== 0 || !hasRoomBeside()) return
    event.preventDefault()
    beside.open(ticket.number)
  }
  return (
    <Link
      id={beside ? cardLinkId(ticket.number) : undefined}
      to="/tickets/$number"
      params={{ number: String(ticket.number) }}
      onClick={onClick}
      aria-current={beside?.number === ticket.number ? 'true' : undefined}
      className="min-w-0 flex-1 rounded-sm text-sm hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
    >
      <span className="font-mono text-xs text-muted-foreground">{ticket.key}</span>{' '}
      <span className="font-medium break-words hyphens-auto">{ticket.title}</span>
    </Link>
  )
}
