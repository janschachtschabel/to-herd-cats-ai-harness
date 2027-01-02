import { createRoute, lazyRouteComponent } from '@tanstack/react-router'
import { type CalendarSearch, calendarSearch } from '@/features/calendars/search'
import { boardSearch } from '@/features/tickets/board/search'
import { appRoute } from './base'
import { pageSearch, skillsSearch } from './search'

// A space and what it holds; every view is its own chunk (as in routes.tsx).
const WikiLayout = lazyRouteComponent(() => import('@/features/wiki/WikiLayout'), 'WikiLayout')
const WikiHome = lazyRouteComponent(() => import('@/features/wiki/WikiHome'), 'WikiHome')
const PageScreen = lazyRouteComponent(() => import('@/features/wiki/PageScreen'), 'PageScreen')
const TrashPage = lazyRouteComponent(() => import('@/features/wiki/trash/TrashPage'), 'TrashPage')
const SpacePage = lazyRouteComponent(() => import('@/features/spaces/SpacePage'), 'SpacePage')
const FilesView = lazyRouteComponent(() => import('@/features/wiki/files/FilesView'), 'FilesView')
const BoardView = lazyRouteComponent(
  () => import('@/features/tickets/board/BoardView'),
  'BoardView',
)
const EpicsView = lazyRouteComponent(
  () => import('@/features/tickets/epics/EpicsView'),
  'EpicsView',
)
const SprintsView = lazyRouteComponent(
  () => import('@/features/tickets/sprints/SprintsView'),
  'SprintsView',
)
const BacklogView = lazyRouteComponent(
  () => import('@/features/tickets/sprints/BacklogView'),
  'BacklogView',
)
const CalendarPage = lazyRouteComponent(
  () => import('@/features/calendars/CalendarPage'),
  'CalendarPage',
)
const BoardList = lazyRouteComponent(() => import('@/features/boards/BoardList'), 'BoardList')
const BoardScreen = lazyRouteComponent(() => import('@/features/boards/BoardScreen'), 'BoardScreen')
const SpaceSkillsView = lazyRouteComponent(
  () => import('@/features/skills/SpaceSkillsView'),
  'SpaceSkillsView',
)
const ProposalsView = lazyRouteComponent(
  () => import('@/features/proposals/ProposalsView'),
  'ProposalsView',
)
const ProposalScreen = lazyRouteComponent(
  () => import('@/features/proposals/ProposalScreen'),
  'ProposalScreen',
)
const SpaceAutomationsView = lazyRouteComponent(
  () => import('@/features/automations/AutomationsPages'),
  'SpaceAutomationsView',
)
const SkillPage = lazyRouteComponent(() => import('@/features/skills/SkillPage'), 'SkillPage')
const SkillProposalScreen = lazyRouteComponent(
  () => import('@/features/skills/proposals/SkillProposalScreen'),
  'SkillProposalScreen',
)

/** A space: its wiki (tree on the left), with the pages, the trash and the settings. */
const spaceRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/spaces/$spaceId',
  // The layout takes the id as a prop, so the route component wraps it; load it here.
  loader: () => WikiLayout.preload?.(),
  component: function SpaceRoute() {
    const { spaceId } = spaceRoute.useParams()
    return <WikiLayout spaceId={spaceId} />
  },
})

const spaceIndexRoute = createRoute({
  getParentRoute: () => spaceRoute,
  path: '/',
  component: WikiHome,
})

/** A page by its path (`/spaces/<id>/p/handbuch/urlaub`); `?view=` opens an editor or
 *  the version history, `?discussion=true` the discussion (at `thread`, `message`). */
const pageRoute = createRoute({
  getParentRoute: () => spaceRoute,
  path: '/p/$',
  validateSearch: pageSearch,
  loader: () => PageScreen.preload?.(),
  component: function PageRoute() {
    const { _splat } = pageRoute.useParams()
    const { view } = pageRoute.useSearch()
    return <PageScreen path={_splat ?? ''} mode={view} />
  },
})

const trashRoute = createRoute({
  getParentRoute: () => spaceRoute,
  path: '/trash',
  component: TrashPage,
})

const spaceSettingsRoute = createRoute({
  getParentRoute: () => spaceRoute,
  path: '/settings',
  loader: () => SpacePage.preload?.(),
  component: function SpaceSettingsRoute() {
    const { spaceId } = spaceSettingsRoute.useParams()
    return <SpacePage spaceId={spaceId} />
  },
})

/** The files of all the space's pages in one list. */
const filesRoute = createRoute({
  getParentRoute: () => spaceRoute,
  path: '/files',
  component: FilesView,
})

/** A space's tickets as a board (its statuses as columns) and its epics. */
const boardRoute = createRoute({
  getParentRoute: () => spaceRoute,
  path: '/board',
  validateSearch: boardSearch,
  loader: () => BoardView.preload?.(),
  component: function BoardRoute() {
    const search = boardRoute.useSearch()
    const navigate = boardRoute.useNavigate()
    return (
      <BoardView
        search={search}
        onSearch={(next, step) => void navigate({ search: next, replace: !step })}
      />
    )
  },
})

const epicsRoute = createRoute({
  getParentRoute: () => spaceRoute,
  path: '/epics',
  component: EpicsView,
})

/** A space's sprints and its backlog (tickets in no sprint), plan M4b. */
const sprintsRoute = createRoute({
  getParentRoute: () => spaceRoute,
  path: '/sprints',
  component: SprintsView,
})

const backlogRoute = createRoute({
  getParentRoute: () => spaceRoute,
  path: '/backlog',
  component: BacklogView,
})

/** A space's whiteboards, and one of them. */
const whiteboardsRoute = createRoute({
  getParentRoute: () => spaceRoute,
  path: '/whiteboards',
  component: BoardList,
})

const whiteboardRoute = createRoute({
  getParentRoute: () => spaceRoute,
  path: '/whiteboards/$boardId',
  loader: () => BoardScreen.preload?.(),
  component: function WhiteboardRoute() {
    const { boardId } = whiteboardRoute.useParams()
    return <BoardScreen key={boardId} boardId={boardId} />
  },
})

/** A space's calendars; the address is the calendar's (`/calendar`), the space its own. */
const spaceCalendarRoute = createRoute({
  getParentRoute: () => spaceRoute,
  path: '/calendar',
  validateSearch: (search: Record<string, unknown>): CalendarSearch => ({
    ...calendarSearch(search),
    space: undefined,
  }),
  loader: () => CalendarPage.preload?.(),
  component: function SpaceCalendarRoute() {
    const { spaceId } = spaceCalendarRoute.useParams()
    const search = spaceCalendarRoute.useSearch()
    const navigate = spaceCalendarRoute.useNavigate()
    return (
      <CalendarPage
        key={spaceId}
        search={{ ...search, space: spaceId }}
        onSearch={(next, options) =>
          void navigate({ search: { ...next, space: undefined }, replace: options?.replace })
        }
      />
    )
  },
})

/** A space's proposals (page editors) and one proposal with its diff and decision. */
const proposalsRoute = createRoute({
  getParentRoute: () => spaceRoute,
  path: '/proposals',
  component: ProposalsView,
})

const proposalRoute = createRoute({
  getParentRoute: () => spaceRoute,
  path: '/proposals/$proposalId',
  loader: () => ProposalScreen.preload?.(),
  component: function ProposalRoute() {
    const { proposalId } = proposalRoute.useParams()
    return <ProposalScreen proposalId={proposalId} />
  },
})

/** A space's skills (`ai.use` or `skill.manage`, and a role in the space);
 *  `?view=proposals`: the proposals for them, for those who decide. */
const skillsRoute = createRoute({
  getParentRoute: () => spaceRoute,
  path: '/skills',
  validateSearch: skillsSearch,
  loader: () => SpaceSkillsView.preload?.(),
  component: function SkillsRoute() {
    const { view } = skillsRoute.useSearch()
    return <SpaceSkillsView view={view ?? 'skills'} />
  },
})

/** A space's automations and event rules (plan M7; the API shows whom what). */
const automationsRoute = createRoute({
  getParentRoute: () => spaceRoute,
  path: '/automations',
  component: SpaceAutomationsView,
})

/** One skill, wherever it belongs (the API answers 404 to whoever may not read it). */
export const skillRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/skills/$skillId',
  loader: () => SkillPage.preload?.(),
  component: function SkillRoute() {
    const { skillId } = skillRoute.useParams()
    return <SkillPage skillId={skillId} />
  },
})

/** One proposal for a skill, wherever it belongs (404 to whoever may not see it). */
export const skillProposalRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/skill-proposals/$proposalId',
  loader: () => SkillProposalScreen.preload?.(),
  component: function SkillProposalRoute() {
    const { proposalId } = skillProposalRoute.useParams()
    return <SkillProposalScreen proposalId={proposalId} />
  },
})

export const spaceTree = spaceRoute.addChildren([
  spaceIndexRoute,
  pageRoute,
  trashRoute,
  spaceSettingsRoute,
  filesRoute,
  boardRoute,
  epicsRoute,
  sprintsRoute,
  backlogRoute,
  whiteboardsRoute,
  whiteboardRoute,
  spaceCalendarRoute,
  skillsRoute,
  automationsRoute,
  proposalsRoute,
  proposalRoute,
])
