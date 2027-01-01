import { useNavigate } from '@tanstack/react-router'
import { Plus } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { useMe } from '@/features/auth/queries'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { useWiki } from '@/features/wiki/WikiContext'
import { ApiError, type Ticket } from '@/lib/api'
import { errorMessage } from '@/lib/errors'
import { notify } from '@/lib/notify'
import { cn } from '@/lib/utils'
import { ticketAbilities } from '../abilities'
import { CreateTicketDialog } from '../CreateTicketDialog'
import { DailyBoard } from '../daily/DailyBoard'
import { boardSprint } from '../daily/logic'
import { useSprintChoices } from '../sprints/queries'
import { BesideContext } from './beside'
import { BoardColumns } from './BoardColumns'
import { BoardFilterBar } from './BoardFilterBar'
import type { CardFocus, MoveCard } from './dnd'
import { type BoardFilters, useBoard, useMoveTicket } from './queries'
import { placeOf } from './place'
import { type BoardSearch, isNarrowed } from './search'
import { TicketPanel } from './TicketPanel'
import { useBoardPeople } from './useBoardPeople'
import { useOpenTicket } from './useOpenTicket'

/** A space's board (`/spaces/<id>/board`): its statuses as columns in their order.
 *  Moving a card changes its status at once; a refusal puts it back and says why.
 *  Grouped by person it is the daily view (plan M4b), on the running sprint unless
 *  another is chosen. Filters, grouping and the ticket open beside it stand in the address
 *  (`search`); opening a ticket is a step one can take back (`step`). */
export function BoardView({
  search,
  onSearch,
}: {
  search: BoardSearch
  onSearch: (next: BoardSearch, step?: boolean) => void
}) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { space } = useWiki()
  const abilities = ticketAbilities(space.my_role)
  const { group, ticket, ...chosen } = search
  const grouped = group === 'assignee'
  const setFilters = (next: BoardFilters) => onSearch({ ...next, group, ticket })
  const sprints = useSprintChoices(space.id)
  const sprint = boardSprint(chosen, grouped, sprints.data)
  const filters: BoardFilters = { ...chosen, sprint }
  const board = useBoard(space.id, filters, !grouped)
  const move = useMoveTicket(space.id, filters)
  const people = useBoardPeople(space.id, board.data)
  const me = useMe()
  // The status a new ticket starts in; `null`: the space's first one.
  const [creating, setCreating] = useState<{ statusId: string | null } | null>(null)
  const open = useOpenTicket(search, onSearch)
  const [focus, setFocus] = useState<CardFocus | null>(null)

  // One way for dragging and the menu. Moved by keyboard or menu, the card takes the
  // focus along to its new place (and back, if the move is refused).
  const onMove: MoveCard = (ticket, statusId, on, next) => {
    if (statusId === ticket.status.id && !next) return
    if (on) setFocus({ ticketId: ticket.id, statusId, on })
    move.mutate(
      { ticket, statusId, next },
      { onError: () => on && setFocus({ ticketId: ticket.id, statusId: ticket.status.id, on }) },
    )
  }
  // A filter (words, a tag) may hide the new ticket: then it is named, with the way to it.
  const onCreated = (ticket: Ticket) => {
    if (!isNarrowed(chosen)) return
    notify({
      id: 'ticket-created',
      text: t('tickets.create.done', { key: ticket.key }),
      action: {
        label: t('tickets.create.show'),
        run: () =>
          void navigate({ to: '/tickets/$number', params: { number: String(ticket.number) } }),
      },
    })
  }

  const conflict = move.error instanceof ApiError && move.error.isVersionConflict
  return (
    <BesideContext value={open.beside}>
      <div className="flex items-start gap-4">
        <section
          aria-labelledby="board-title"
          className={cn('flex min-w-0 flex-1 flex-col gap-4', ticket && 'max-xl:hidden')}
        >
          <div className="flex flex-wrap items-end justify-between gap-3">
            <h2
              id="board-title"
              ref={open.heading}
              tabIndex={-1}
              className="text-base font-semibold focus:outline-none"
            >
              {t('tickets.board.title')}
            </h2>
            {abilities.create && (
              <Button onClick={() => setCreating({ statusId: null })}>
                <Plus aria-hidden />
                {t('tickets.create.open')}
              </Button>
            )}
          </div>
          <BoardFilterBar
            spaceId={space.id}
            filters={chosen}
            onChange={setFilters}
            sprint={sprint}
            sprints={sprints.data ?? []}
            people={people}
            grouped={grouped}
            onGrouped={(next) =>
              onSearch({ ...chosen, ticket, group: next ? 'assignee' : undefined })
            }
          />
          {move.error ? (
            <p
              role="alert"
              className="rounded-md border border-destructive/40 bg-destructive/5 p-2 text-sm"
            >
              {conflict ? t('tickets.board.conflict') : errorMessage(t, move.error)}
            </p>
          ) : null}
          {grouped ? (
            <DailyBoard
              spaceId={space.id}
              filters={filters}
              onFilters={(next) => setFilters({ ...chosen, assignee: next.assignee })}
              movable={abilities.edit}
              onMove={(ticket, statusId) => onMove(ticket, statusId)}
            />
          ) : board.isPending ? (
            <LoadingState rows={3} />
          ) : board.isError ? (
            <ErrorState error={board.error} onRetry={() => void board.refetch()} />
          ) : (
            <BoardColumns
              spaceId={space.id}
              board={board.data}
              filters={filters}
              movable={abilities.edit}
              onMove={onMove}
              onStart={() => move.reset()}
              focus={focus}
              onFocused={() => setFocus(null)}
              onCreate={abilities.create ? (statusId) => setCreating({ statusId }) : undefined}
            />
          )}
          {abilities.create && (
            <CreateTicketDialog
              open={creating !== null}
              onOpenChange={(open) => !open && setCreating(null)}
              spaces={[space]}
              statusId={creating?.statusId ?? undefined}
              kind={filters.kind}
              place={placeOf(filters, people, me, abilities)}
              onCreated={onCreated}
            />
          )}
        </section>
        {ticket && (
          <TicketPanel number={ticket} takesFocus={open.takesFocus} onClose={open.close} />
        )}
      </div>
    </BesideContext>
  )
}
