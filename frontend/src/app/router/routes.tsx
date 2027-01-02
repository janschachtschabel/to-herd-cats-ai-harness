import { createRoute, lazyRouteComponent, notFound, redirect } from '@tanstack/react-router'
import { calendarSearch } from '@/features/calendars/search'
import { pageQuery } from '@/features/wiki/queries'
import { ticketSearch } from '@/features/tickets/filters'
import { adminTree } from './adminRoutes'
import { aiWorkRoutes } from './aiRoutes'
import { appRoute, loginRoute, rootRoute } from './base'
import { calendarAccountsSearch, messageSearch, pageTargetSearch, profileSearch } from './search'
import { skillProposalRoute, skillRoute, spaceTree } from './spaceRoutes'
import { tokenRoutes } from './tokenRoutes'
import { driveRoutes } from './driveRoutes'
import { mailRoutes } from './mailRoutes'
import { boardRoutes } from './boardRoutes'
import { peopleRoutes } from './peopleRoutes'
import { setupRoute, welcomeRoute } from './setupRoutes'

export type { RouterContext } from './base'

// Every page is its own chunk, loaded when its route is entered or hovered (intent
// preload), so the first load carries only the shell and the page in view.
const SpacesPage = lazyRouteComponent(() => import('@/features/spaces/SpacesPage'), 'SpacesPage')
const ProfilePage = lazyRouteComponent(
  () => import('@/features/profile/ProfilePage'),
  'ProfilePage',
)
const ConversationScreen = lazyRouteComponent(
  () => import('@/features/messaging/conversation/ConversationScreen'),
  'ConversationScreen',
)
const MyBoardPage = lazyRouteComponent(
  () => import('@/features/tickets/my-board/MyBoardPage'),
  'MyBoardPage',
)
const TicketsPage = lazyRouteComponent(
  () => import('@/features/tickets/TicketsPage'),
  'TicketsPage',
)
const TicketScreen = lazyRouteComponent(
  () => import('@/features/tickets/TicketScreen'),
  'TicketScreen',
)
const CalendarPage = lazyRouteComponent(
  () => import('@/features/calendars/CalendarPage'),
  'CalendarPage',
)
const AccountsPage = lazyRouteComponent(
  () => import('@/features/calendars/accounts/AccountsPage'),
  'AccountsPage',
)
const ConflictsPage = lazyRouteComponent(
  () => import('@/features/calendars/conflicts/ConflictsPage'),
  'ConflictsPage',
)
const ActivityPage = lazyRouteComponent(
  () => import('@/features/activity/ActivityPage'),
  'ActivityPage',
)

const indexRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/',
  beforeLoad: () => {
    throw redirect({ to: '/spaces' })
  },
})

const spacesRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/spaces',
  component: SpacesPage,
})

/** A page by its id, for links into its discussion (search hits, the activity):
 *  looks the page up and goes to its path with the discussion open; `file` (a file
 *  hit of the search, plan M5 rest Task 6) opens the page alone. */
const pageByIdRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/go/page/$pageId',
  validateSearch: pageTargetSearch,
  loaderDeps: ({ search }) => search,
  loader: async ({ context, params, deps, location }) => {
    const page = await context.queryClient.fetchQuery(pageQuery(params.pageId)).catch(() => {
      throw notFound()
    })
    const { file, ...message } = deps
    throw redirect({
      to: '/spaces/$spaceId/p/$',
      params: { spaceId: page.space_id, _splat: page.path },
      search: file ? {} : { discussion: true, ...message },
      hash: location.hash,
      replace: true,
    })
  },
})

/** A channel or direct message; `thread` opens a thread beside it. */
const conversationRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/c/$conversationId',
  validateSearch: messageSearch,
  loader: () => ConversationScreen.preload?.(),
  component: function ConversationRoute() {
    const { conversationId } = conversationRoute.useParams()
    const { thread, message } = conversationRoute.useSearch()
    return <ConversationScreen conversationId={conversationId} thread={thread} message={message} />
  },
})

/** Tickets across spaces; without filters "my tickets" (filters stand in the address). */
const ticketsRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/tickets',
  validateSearch: ticketSearch,
  loader: () => TicketsPage.preload?.(),
  component: function TicketsRoute() {
    const search = ticketsRoute.useSearch()
    const navigate = ticketsRoute.useNavigate()
    return (
      <TicketsPage
        search={search}
        onSearch={(next) => void navigate({ search: next, replace: true })}
      />
    )
  },
})

/** My tickets of every space as a board by status category (plan M4b). */
const myBoardRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/my-board',
  component: MyBoardPage,
})

/** A ticket by its number (`/tickets/42`); `thread`/`message` as for conversations. */
const ticketRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/tickets/$number',
  validateSearch: messageSearch,
  loader: ({ params }) => {
    if (!/^[1-9]\d{0,8}$/.test(params.number)) throw notFound()
    return TicketScreen.preload?.()
  },
  component: function TicketRoute() {
    const { number } = ticketRoute.useParams()
    const { thread, message } = ticketRoute.useSearch()
    return <TicketScreen number={Number(number)} thread={thread} message={message} />
  },
})

/** The calendar (plan M10): view and day in the address; `space` leads to that
 *  space's (`spaceRoutes`); `event` and `subscription` open one (M10a-C-8). */
const calendarRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/calendar',
  validateSearch: calendarSearch,
  beforeLoad: ({ search: { space, ...search } }) => {
    if (space)
      throw redirect({ to: '/spaces/$spaceId/calendar', params: { spaceId: space }, search })
  },
  loader: () => CalendarPage.preload?.(),
  component: function CalendarRoute() {
    const search = calendarRoute.useSearch()
    const navigate = calendarRoute.useNavigate()
    return (
      <CalendarPage
        search={search}
        onSearch={(next, options) => void navigate({ search: next, replace: options?.replace })}
      />
    )
  },
})

/** My connected calendars (plan M10 task 17); Google's consent comes back here with
 *  `status`. */
const calendarAccountsRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/calendar/accounts',
  validateSearch: calendarAccountsSearch,
  loader: () => AccountsPage.preload?.(),
  component: function CalendarAccountsRoute() {
    const { status } = calendarAccountsRoute.useSearch()
    const navigate = calendarAccountsRoute.useNavigate()
    return (
      <AccountsPage
        status={status}
        onStatusShown={() => void navigate({ search: {}, replace: true })}
      />
    )
  },
})

/** The local versions my linked events lost against their provider's (task 17). */
const calendarConflictsRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/calendar/conflicts',
  component: ConflictsPage,
})

const activityRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/activity',
  component: ActivityPage,
})

const profileRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/profile',
  validateSearch: profileSearch,
  loader: () => ProfilePage.preload?.(),
  component: function ProfileRoute() {
    const { linked, link_error } = profileRoute.useSearch()
    return <ProfilePage linked={linked} linkError={link_error} />
  },
})

export const routeTree = rootRoute.addChildren([
  loginRoute,
  setupRoute,
  appRoute.addChildren([
    indexRoute,
    spacesRoute,
    spaceTree,
    skillRoute,
    skillProposalRoute,
    pageByIdRoute,
    conversationRoute,
    ticketsRoute,
    myBoardRoute,
    ticketRoute,
    calendarRoute,
    calendarAccountsRoute,
    calendarConflictsRoute,
    activityRoute,
    profileRoute,
    ...boardRoutes,
    ...peopleRoutes,
    ...tokenRoutes,
    ...driveRoutes,
    ...mailRoutes,
    ...aiWorkRoutes,
    welcomeRoute,
    adminTree,
  ]),
])
