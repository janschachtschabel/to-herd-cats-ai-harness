import { useNavigate, useParams } from '@tanstack/react-router'
import {
  CalendarPlus,
  FilePlus,
  type LucideIcon,
  MessageSquarePlus,
  Plus,
  SquareKanban,
  StickyNote,
} from 'lucide-react'
import { lazy, Suspense, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { useMe } from '@/features/auth/queries'
import { boardAbilities } from '@/features/boards/abilities'
import { calendarAbilities } from '@/features/calendars/abilities'
import { canOpenDm } from '@/features/messaging/abilities'
import { makesPages } from '@/features/shared/pageRights'
import { useSidebarSpaces } from '@/features/spaces/queries'
import { ticketAbilities } from '@/features/tickets/abilities'
import { startingSpace } from '@/features/tickets/lastSpace'
import type { Me, Space } from '@/lib/api'

const CreateTicketDialog = lazy(() =>
  import('@/features/tickets/CreateTicketDialog').then((m) => ({ default: m.CreateTicketDialog })),
)
const NewPageDialog = lazy(() =>
  import('@/features/wiki/NewPageDialog').then((m) => ({ default: m.NewPageDialog })),
)
const NewBoardDialog = lazy(() =>
  import('@/features/boards/BoardDialog').then((m) => ({ default: m.NewBoardDialog })),
)
const DmDialog = lazy(() =>
  import('@/features/messaging/DmDialog').then((m) => ({ default: m.DmDialog })),
)

const KINDS = ['ticket', 'page', 'event', 'dm', 'board'] as const
type Kind = (typeof KINDS)[number]

const ICONS: Record<Kind, LucideIcon> = {
  ticket: SquareKanban,
  page: FilePlus,
  event: CalendarPlus,
  dm: MessageSquarePlus,
  board: StickyNote,
}

/** The spaces where each kind may be made; a direct message needs none. */
function placesOf(me: Me | null, spaces: Space[]): Record<Exclude<Kind, 'dm'>, Space[]> {
  return {
    ticket: spaces.filter((s) => ticketAbilities(s.my_role).create),
    page: spaces.filter((s) => makesPages(s.my_role)),
    event: spaces.filter((s) => calendarAbilities(s.my_role, 'local').write),
    board: spaces.filter((s) => boardAbilities(me, s.my_role).edit),
  }
}

const hereFirst = (spaces: Space[], here: string | undefined) => [
  ...spaces.filter((space) => space.id === here),
  ...spaces.filter((space) => space.id !== here),
]

/** Makes something new from every page, in the space one is in where that may be. */
export function NewMenu() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const me = useMe()
  const here = useParams({ strict: false, select: (p) => p.spaceId })
  const places = placesOf(me, useSidebarSpaces().items)
  const [making, setMaking] = useState<Kind | null>(null)
  const offered = KINDS.filter((kind) => (kind === 'dm' ? canOpenDm(me) : places[kind].length > 0))
  if (offered.length === 0) return null
  const dialog = { open: true, onOpenChange: (open: boolean) => !open && setMaking(null) }
  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button variant="outline" size="sm" aria-label={t('quick.new.open')}>
            <Plus aria-hidden />
            <span className="max-sm:hidden">{t('quick.new.open')}</span>
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent>
          {offered.map((kind) => {
            const Icon = ICONS[kind]
            return (
              <DropdownMenuItem
                key={kind}
                onSelect={() =>
                  kind === 'event'
                    ? void navigate({ to: '/calendar', search: { create: true } })
                    : setMaking(kind)
                }
              >
                <Icon aria-hidden />
                {t(`quick.new.${kind}`)}
              </DropdownMenuItem>
            )
          })}
        </DropdownMenuContent>
      </DropdownMenu>
      <Suspense fallback={null}>
        {making === 'ticket' && (
          <CreateTicketDialog {...dialog} spaces={places.ticket} spaceId={here} />
        )}
        {making === 'page' && (
          <NewPageDialog
            {...dialog}
            spaces={places.page}
            spaceId={startingSpace(places.page, me?.user.id, here)!.id}
          />
        )}
        {making === 'dm' && <DmDialog {...dialog} />}
        {making === 'board' && (
          <NewBoardDialog
            {...dialog}
            spaces={hereFirst(places.board, here)}
            onMade={(board) => {
              setMaking(null)
              void navigate({
                to: '/spaces/$spaceId/whiteboards/$boardId',
                params: { spaceId: board.space_id, boardId: board.id },
              })
            }}
          />
        )}
      </Suspense>
    </>
  )
}
