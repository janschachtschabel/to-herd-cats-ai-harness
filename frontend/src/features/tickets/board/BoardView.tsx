import {
  DndContext,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
  type Announcements,
  type DragEndEvent,
} from '@dnd-kit/core'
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
import { ticketAbilities } from '../abilities'
import { CreateTicketDialog } from '../CreateTicketDialog'
import { DailyBoard } from '../daily/DailyBoard'
import { boardSprint } from '../daily/logic'
import { useSprintChoices } from '../sprints/queries'
import { BoardColumn } from './BoardColumn'
import { BoardFilterBar } from './BoardFilterBar'
import { type CardData, type CardFocus, columnCoordinates, dropTarget, type MoveCard } from './dnd'
import { type BoardFilters, useBoard, useMoveTicket } from './queries'
import { placeOf } from './place'
import { type BoardSearch, isNarrowed } from './search'
import { useBoardPeople } from './useBoardPeople'

/** A space's board (`/spaces/<id>/board`): its statuses as columns in their order.
 *  Moving a card changes its status at once; a refusal puts it back and says why.
 *  Grouped by person it is the daily view (plan M4b), on the running sprint unless
 *  another is chosen. Filters and grouping stand in the address (`search`). */
export function BoardView({
  search,
  onSearch,
}: {
  search: BoardSearch
  onSearch: (next: BoardSearch) => void
}) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { space } = useWiki()
  const abilities = ticketAbilities(space.my_role)
  const { group, ...chosen } = search
  const grouped = group === 'assignee'
  const setFilters = (next: BoardFilters) => onSearch({ ...next, group })
  const sprints = useSprintChoices(space.id)
  const sprint = boardSprint(chosen, grouped, sprints.data)
  const filters: BoardFilters = { ...chosen, sprint }
  const board = useBoard(space.id, filters, !grouped)
  const move = useMoveTicket(space.id, filters)
  const people = useBoardPeople(space.id, board.data)
  const me = useMe()
  // The status a new ticket starts in; `null`: the space's first one.
  const [creating, setCreating] = useState<{ statusId: string | null } | null>(null)
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 6 } }),
    useSensor(KeyboardSensor, { coordinateGetter: columnCoordinates }),
  )

  const [focus, setFocus] = useState<CardFocus | null>(null)

  // One way for dragging and the menu. Moved by keyboard or menu, the card takes the
  // focus along to its new column (and back, if the move is refused).
  const onMove: MoveCard = (ticket, statusId, on) => {
    if (statusId === ticket.status.id) return
    if (on) setFocus({ ticketId: ticket.id, statusId, on })
    move.mutate(
      { ticket, statusId },
      { onError: () => on && setFocus({ ticketId: ticket.id, statusId: ticket.status.id, on }) },
    )
  }
  const onDragEnd = (event: DragEndEvent) => {
    const target = dropTarget(event)
    const keyboard = event.activatorEvent instanceof KeyboardEvent
    if (target) onMove(target.ticket, target.statusId, keyboard ? 'grip' : undefined)
  }

  const nameOf = (id: string | number | undefined) =>
    board.data?.columns.find((c) => c.status.id === id)?.status.name ?? ''
  const keyOf = (data: unknown) => (data as CardData | undefined)?.ticket.key ?? ''
  const announcements: Announcements = {
    onDragStart: ({ active }) => t('tickets.board.dnd.start', { key: keyOf(active.data.current) }),
    onDragOver: ({ active, over }) =>
      over
        ? t('tickets.board.dnd.over', { key: keyOf(active.data.current), status: nameOf(over.id) })
        : t('tickets.board.dnd.outside', { key: keyOf(active.data.current) }),
    onDragEnd: ({ active, over }) =>
      over
        ? t('tickets.board.dnd.end', { key: keyOf(active.data.current), status: nameOf(over.id) })
        : t('tickets.board.dnd.cancel', { key: keyOf(active.data.current) }),
    onDragCancel: ({ active }) =>
      t('tickets.board.dnd.cancel', { key: keyOf(active.data.current) }),
  }

  // A filter (words, a tag) may hide the new ticket: then it is named, with the way to it.
  const onCreated = (ticket: Ticket) => {
    if (!isNarrowed(chosen) && !grouped) return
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
    <section aria-labelledby="board-title" className="flex flex-col gap-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h2 id="board-title" className="text-base font-semibold">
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
        onGrouped={(next) => onSearch({ ...chosen, group: next ? 'assignee' : undefined })}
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
        <DndContext
          sensors={sensors}
          onDragStart={() => move.reset()}
          onDragEnd={onDragEnd}
          accessibility={{
            announcements,
            screenReaderInstructions: { draggable: t('tickets.board.dnd.instructions') },
          }}
        >
          <div
            className="relative -mx-1 flex gap-3 overflow-x-auto px-1 pb-3"
            role="group"
            aria-label={t('tickets.board.columns')}
          >
            {board.data.columns.map((column) => (
              <BoardColumn
                key={column.status.id}
                spaceId={space.id}
                column={column}
                statuses={board.data.columns.map((c) => c.status)}
                filters={filters}
                movable={abilities.edit}
                onMove={onMove}
                focus={focus}
                onFocused={() => setFocus(null)}
                onCreate={
                  abilities.create ? () => setCreating({ statusId: column.status.id }) : undefined
                }
              />
            ))}
          </div>
        </DndContext>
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
  )
}
