import { useDraggable, useDroppable } from '@dnd-kit/core'
import { ArrowDown, ArrowUp, GripVertical, Layers, MoreHorizontal } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { useTranslation } from 'react-i18next'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { Schemas, TicketSummary } from '@/lib/api'
import { cn } from '@/lib/utils'
import { AssigneeLabel, DueLabel, KindLabel, PriorityMark } from '../parts'
import { PickupBadge } from '../PickupBadge'
import { useBeside } from './beside'
import { CardLink } from './CardLink'
import type { CardData, CardFocus, MoveCard } from './dnd'
import { spotId } from './placing'

/** A ticket on the board: key, title, what it belongs to, kind, priority, due day, tags and
 *  who has it (nobody goes without saying). With
 *  `ticket.edit` it moves between and within columns by dragging (the whole card with a pointer;
 *  the grip with the keyboard: Space, arrows, Space) or through its menu
 *  (the status, one place up or down). It is a drop target itself. */
export function BoardCard({
  ticket,
  statuses,
  movable,
  onMove,
  above,
  below,
  focus,
  onFocused,
}: {
  ticket: TicketSummary
  statuses: Schemas['StatusRef'][]
  movable: boolean
  onMove: MoveCard
  /** The cards around it, for moving it past one; absent at the ends. */
  above?: TicketSummary
  below?: TicketSummary
  /** Set once the card shows in the column it was moved to by keyboard or menu. */
  focus?: CardFocus['on']
  onFocused: () => void
}) {
  const { t } = useTranslation()
  const grip = useRef<HTMLButtonElement | null>(null)
  const menu = useRef<HTMLButtonElement | null>(null)
  useEffect(() => {
    if (!focus) return
    ;(focus === 'grip' ? grip : menu).current?.focus()
    onFocused()
  }, [focus, onFocused])
  const data: CardData = { ticket }
  const { setNodeRef, setActivatorNodeRef, transform, isDragging, listeners, attributes } =
    useDraggable({ id: ticket.id, data, disabled: !movable })
  const spot = useDroppable({ id: spotId(ticket.id), data, disabled: !movable })
  const open = useBeside()?.number === ticket.number
  const moveBy = (next: TicketSummary | undefined, side: 'before' | 'after') =>
    next && onMove(ticket, ticket.status.id, 'menu', { id: next.id, side })
  const style = transform
    ? { transform: `translate3d(${transform.x}px, ${transform.y}px, 0)` }
    : undefined
  return (
    <article
      ref={(node) => {
        setNodeRef(node)
        spot.setNodeRef(node)
      }}
      style={style}
      aria-label={`${ticket.key} ${ticket.title}`}
      className={cn(
        'flex touch-manipulation flex-col gap-1.5 rounded-lg border bg-background p-2.5 shadow-xs',
        open && 'border-primary ring-1 ring-primary',
        isDragging && 'relative z-10 shadow-lg ring-2 ring-ring',
      )}
      {...(movable ? listeners : {})}
    >
      <div className="flex items-start gap-1">
        {movable && (
          <button
            type="button"
            ref={(node) => {
              grip.current = node
              setActivatorNodeRef(node)
            }}
            {...attributes}
            aria-label={t('tickets.board.moveCard', { key: ticket.key })}
            className="-ml-1 cursor-grab rounded-sm p-0.5 text-muted-foreground hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
          >
            <GripVertical className="size-4" aria-hidden />
          </button>
        )}
        <CardLink ticket={ticket} />
        {movable && (
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                ref={menu}
                variant="ghost"
                size="icon-xs"
                aria-label={t('tickets.board.cardMenu', { key: ticket.key })}
              >
                <MoreHorizontal aria-hidden />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-56">
              <DropdownMenuLabel>{t('tickets.board.statusMenu')}</DropdownMenuLabel>
              <DropdownMenuRadioGroup
                value={ticket.status.id}
                onValueChange={(statusId) => onMove(ticket, statusId, 'menu')}
              >
                {statuses.map((status) => (
                  <DropdownMenuRadioItem key={status.id} value={status.id}>
                    {status.name}
                  </DropdownMenuRadioItem>
                ))}
              </DropdownMenuRadioGroup>
              <DropdownMenuSeparator />
              <DropdownMenuItem disabled={!above} onSelect={() => moveBy(above, 'before')}>
                <ArrowUp aria-hidden />
                {t('tickets.board.moveUp')}
              </DropdownMenuItem>
              <DropdownMenuItem disabled={!below} onSelect={() => moveBy(below, 'after')}>
                <ArrowDown aria-hidden />
                {t('tickets.board.moveDown')}
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        )}
      </div>
      {ticket.parent && (
        <p className="flex min-w-0 items-center gap-1 text-xs text-muted-foreground">
          <Layers className="size-3.5 shrink-0" aria-hidden />
          <span className="sr-only">{t('tickets.fields.parent')}: </span>
          <span className="truncate">{ticket.parent.title}</span>
        </p>
      )}
      <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1">
        <KindLabel kind={ticket.kind} />
        <PriorityMark priority={ticket.priority} />
        <DueLabel due={ticket.due_on} />
      </div>
      {ticket.tags.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {ticket.tags.map((tag) => (
            <Badge key={tag.id} variant="outline" className="max-w-full font-normal">
              <span className="truncate">{tag.name}</span>
            </Badge>
          ))}
        </div>
      )}
      {ticket.assignee && <AssigneeLabel assignee={ticket.assignee} />}
      {ticket.awaiting_pickup && <PickupBadge />}
    </article>
  )
}
