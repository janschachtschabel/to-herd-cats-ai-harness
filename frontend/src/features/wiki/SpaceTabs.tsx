import { Link } from '@tanstack/react-router'
import {
  BookOpen,
  Bot,
  CalendarClock,
  CalendarDays,
  Files,
  Inbox,
  Layers,
  ScrollText,
  SquareKanban,
  StickyNote,
  Ticket,
  Timer,
} from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { automationAbilities } from '@/features/automations/abilities'
import { boardAbilities } from '@/features/boards/abilities'
import { calendarAbilities } from '@/features/calendars/abilities'
import { ProposalsTab } from '@/features/proposals/ProposalsTab'
import { TabRow, tabLook } from '@/features/shared/TabRow'
import { skillAbilities } from '@/features/skills/abilities'
import { ticketAbilities } from '@/features/tickets/abilities'
import type { Me, Space } from '@/lib/api'
import { wikiAbilities } from './abilities'

const TICKET_VIEWS = [
  { view: 'board', to: '/spaces/$spaceId/board', icon: SquareKanban },
  { view: 'epics', to: '/spaces/$spaceId/epics', icon: Layers },
  { view: 'sprints', to: '/spaces/$spaceId/sprints', icon: Timer },
  { view: 'backlog', to: '/spaces/$spaceId/backlog', icon: Inbox },
] as const

const AI_VIEWS = [
  {
    view: 'skills',
    to: '/spaces/$spaceId/skills',
    icon: ScrollText,
    labelKey: 'skills.tab',
  },
  {
    view: 'automations',
    to: '/spaces/$spaceId/automations',
    icon: CalendarClock,
    labelKey: 'automations.space.tab',
  },
] as const

export type SpaceView =
  | 'wiki'
  | 'files'
  | 'proposals'
  | 'whiteboards'
  | 'settings'
  | (typeof TICKET_VIEWS)[number]['view']
  | (typeof AI_VIEWS)[number]['view']

/** The views of a space as few tabs: its wiki (pages, trash), its files, its proposals
 *  for page editors (with the number of open ones), with `ticket.read` its tickets, with
 *  `board.read` its whiteboards (while they are switched on), with
 *  `calendar.read` its calendar (the calendar page filtered to the space), and with AI
 *  and a role here (or the right to manage them) its skills and automatic tasks. Tickets
 *  and AI hold several views: a second row names them while one is open. */
export function SpaceTabs({
  space,
  me,
  current,
}: {
  space: Space
  me: Me | null
  current: SpaceView
}) {
  const { t } = useTranslation()
  const params = { spaceId: space.id }
  const look = (view: SpaceView) => tabLook(current === view ? 'page' : 'none')
  const ticketsOpen = TICKET_VIEWS.some(({ view }) => view === current)
  const may = {
    skills: skillAbilities(me, space).read,
    automations: automationAbilities(me, space).list,
  }
  const aiViews = AI_VIEWS.filter(({ view }) => may[view])
  const aiOpen = aiViews.some(({ view }) => view === current)
  return (
    <div className="mb-4 flex flex-col gap-2 print:hidden">
      <TabRow label={t('tickets.space.views')}>
        <Link to="/spaces/$spaceId" params={params} {...look('wiki')}>
          <BookOpen className="size-4" aria-hidden />
          {t('tickets.space.wiki')}
        </Link>
        <Link to="/spaces/$spaceId/files" params={params} {...look('files')}>
          <Files className="size-4" aria-hidden />
          {t('wiki.files.title')}
        </Link>
        {wikiAbilities(space, me).edit && (
          <ProposalsTab space={space} linkProps={look('proposals')} />
        )}
        {ticketAbilities(space.my_role).read && (
          <Link
            to="/spaces/$spaceId/board"
            params={params}
            {...tabLook(ticketsOpen ? 'group' : 'none')}
          >
            <Ticket className="size-4" aria-hidden />
            {t('tickets.space.tickets')}
          </Link>
        )}
        {boardAbilities(me, space.my_role).read && (
          <Link to="/spaces/$spaceId/whiteboards" params={params} {...look('whiteboards')}>
            <StickyNote className="size-4" aria-hidden />
            {t('boards.title')}
          </Link>
        )}
        {calendarAbilities(space.my_role).read && (
          <Link to="/calendar" search={{ space: space.id }} {...tabLook('none')}>
            <CalendarDays className="size-4" aria-hidden />
            {t('nav.calendar')}
          </Link>
        )}
        {aiViews[0] && (
          <Link to={aiViews[0].to} params={params} {...tabLook(aiOpen ? 'group' : 'none')}>
            <Bot className="size-4" aria-hidden />
            {t('tickets.space.ai')}
          </Link>
        )}
      </TabRow>
      {ticketsOpen && (
        <TabRow label={t('tickets.space.tickets')} nested>
          {TICKET_VIEWS.map(({ view, to, icon: Icon }) => (
            <Link
              key={view}
              to={to}
              params={params}
              {...tabLook(view === current ? 'page' : 'none', true)}
            >
              <Icon className="size-4" aria-hidden />
              {t(`tickets.space.${view}`)}
            </Link>
          ))}
        </TabRow>
      )}
      {aiOpen && (
        <TabRow label={t('tickets.space.ai')} nested>
          {aiViews.map(({ view, to, icon: Icon, labelKey }) => (
            <Link
              key={view}
              to={to}
              params={params}
              {...tabLook(view === current ? 'page' : 'none', true)}
            >
              <Icon className="size-4" aria-hidden />
              {t(labelKey)}
            </Link>
          ))}
        </TabRow>
      )}
    </div>
  )
}
