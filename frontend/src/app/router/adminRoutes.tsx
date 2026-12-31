import { createRoute, lazyRouteComponent, notFound } from '@tanstack/react-router'
import { adminLinks } from '@/app/shell/nav'
import { hasPermission } from '@/features/auth/queries'
import { adminRoute, requirePermission } from './adminBase'
import { adminAiRoutes } from './adminAiRoutes'
import { backupSearch, usersSearch } from './search'

const UsersPage = lazyRouteComponent(() => import('@/features/admin/users/UsersPage'), 'UsersPage')
const GroupsPage = lazyRouteComponent(
  () => import('@/features/admin/groups/GroupsPage'),
  'GroupsPage',
)
const GroupPage = lazyRouteComponent(() => import('@/features/admin/groups/GroupPage'), 'GroupPage')
const OidcProvidersPage = lazyRouteComponent(
  () => import('@/features/admin/oidc/OidcProvidersPage'),
  'OidcProvidersPage',
)
const TagsPage = lazyRouteComponent(() => import('@/features/admin/tags/TagsPage'), 'TagsPage')
const AuditPage = lazyRouteComponent(() => import('@/features/admin/audit/AuditPage'), 'AuditPage')
const DmInspectPage = lazyRouteComponent(
  () => import('@/features/admin/dm-inspect/DmInspectPage'),
  'DmInspectPage',
)
const CalendarSettingsPage = lazyRouteComponent(
  () => import('@/features/calendars/admin/CalendarSettingsPage'),
  'CalendarSettingsPage',
)

const BoardSettingsPage = lazyRouteComponent(
  () => import('@/features/admin/boards/BoardSettingsPage'),
  'BoardSettingsPage',
)
const IntegrationsPage = lazyRouteComponent(
  () => import('@/features/admin/integrations/IntegrationsPage'),
  'IntegrationsPage',
)

const BackupPage = lazyRouteComponent(() => import('@/features/backup/BackupPage'), 'BackupPage')
const AdminHome = lazyRouteComponent(() => import('@/features/admin/AdminHome'), 'AdminHome')
const SystemPage = lazyRouteComponent(
  () => import('@/features/admin/system/SystemPage'),
  'SystemPage',
)

const adminIndexRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/',
  // An overview of the pages one may open (plan Schlusspaket Task 8), not a redirect.
  loader: ({ context }) => {
    if (adminLinks(context.me).length === 0) throw notFound()
  },
  component: AdminHome,
})

/** People (`user.manage`); `?filter=pending`: the self-registered accounts awaiting
 *  approval. */
const usersRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/users',
  validateSearch: usersSearch,
  loader: async ({ context }) => {
    requirePermission(context.me, 'user.manage')
    await UsersPage.preload?.()
  },
  component: function UsersRoute() {
    const { filter } = usersRoute.useSearch()
    return <UsersPage filter={filter ?? 'all'} />
  },
})

/** Sign-in providers (plan M9): Google and other OIDC providers, self-registration. */
const signInRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/sign-in',
  loader: ({ context }) => requirePermission(context.me, 'user.manage'),
  component: OidcProvidersPage,
})

const groupsRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/groups',
  loader: ({ context }) => requirePermission(context.me, 'group.manage'),
  component: GroupsPage,
})

const groupRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/groups/$groupId',
  loader: async ({ context }) => {
    requirePermission(context.me, 'group.manage')
    await GroupPage.preload?.()
  },
  component: function GroupRoute() {
    const { groupId } = groupRoute.useParams()
    return <GroupPage groupId={groupId} />
  },
})

const tagsRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/tags',
  loader: ({ context }) => requirePermission(context.me, 'tag.manage'),
  component: TagsPage,
})

const auditRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/audit',
  loader: ({ context }) => requirePermission(context.me, 'audit.read'),
  component: AuditPage,
})

const dmInspectRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/dm-inspect',
  loader: ({ context }) => requirePermission(context.me, 'dm.inspect'),
  component: DmInspectPage,
})

/** Google Drive and mailboxes (plan M11 task 7): the switches (each with its own
 *  manage right), the Drive apps and connections. */
const integrationsRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/integrations',
  loader: ({ context }) => {
    if (!hasPermission(context.me, 'drive.manage') && !hasPermission(context.me, 'mail.manage'))
      throw notFound()
  },
  component: IntegrationsPage,
})

/** The calendar switches (plan M10 task 12b): syncing one's own external calendars and
 *  feeds for other calendar apps (`calendar.manage`). */
const calendarSettingsRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/calendar',
  loader: ({ context }) => requirePermission(context.me, 'calendar.manage'),
  component: CalendarSettingsPage,
})

/** The switch of the whiteboards (`board.manage`). */
const boardSettingsRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/whiteboards',
  loader: ({ context }) => requirePermission(context.me, 'board.manage'),
  component: BoardSettingsPage,
})

/** Backups of the installation (plan M9 task 13): owners only (`backup.manage`). */
const backupRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/backup',
  validateSearch: backupSearch,
  loader: async ({ context }) => {
    requirePermission(context.me, 'backup.manage')
    await BackupPage.preload?.()
  },
  component: function BackupRoute() {
    const { status } = backupRoute.useSearch()
    const navigate = backupRoute.useNavigate()
    return (
      <BackupPage
        status={status}
        onStatusShown={() => void navigate({ search: {}, replace: true })}
      />
    )
  },
})

/** What the operator configured (plan Schlusspaket decision 15): `audit.read`. */
const systemRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/system',
  loader: ({ context }) => requirePermission(context.me, 'audit.read'),
  component: SystemPage,
})

/** The administration (`/admin/...`): each page only for those with its right. */
export const adminTree = adminRoute.addChildren([
  adminIndexRoute,
  usersRoute,
  signInRoute,
  groupsRoute,
  groupRoute,
  tagsRoute,
  auditRoute,
  dmInspectRoute,
  ...adminAiRoutes,
  calendarSettingsRoute,
  integrationsRoute,
  boardSettingsRoute,
  backupRoute,
  systemRoute,
])
