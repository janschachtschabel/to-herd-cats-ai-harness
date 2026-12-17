import { createRoute, lazyRouteComponent, redirect } from '@tanstack/react-router'
import { meQuery } from '@/features/auth/queries'
import { setupQuery } from '@/features/setup/queries'
import { requirePermission } from './adminBase'
import { appRoute, rootRoute } from './base'

// The setup wizard (plan Einrichtungsassistent, Task 3): its own chunk, before the
// sign-in, shown only while the server says the installation is open.
const SetupPage = lazyRouteComponent(() => import('@/features/setup/SetupPage'), 'SetupPage')
const WelcomePage = lazyRouteComponent(
  () => import('@/features/setup/welcome/WelcomePage'),
  'WelcomePage',
)

/** `/setup`: someone signed in goes on to the spaces; a closed wizard, or one whose
 *  state could not be read, is the sign-in (in doubt closed, decision 14). */
export const setupRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/setup',
  beforeLoad: async ({ context }) => {
    const me = await context.queryClient.ensureQueryData(meQuery)
    if (me) throw redirect({ to: '/spaces' })
    const status = await context.queryClient.fetchQuery(setupQuery)
    if (!status.open) throw redirect({ to: '/login' })
  },
  loader: () => SetupPage.preload?.(),
  component: function SetupRoute() {
    const navigate = setupRoute.useNavigate()
    return <SetupPage onDone={() => void navigate({ to: '/welcome' })} />
  },
})

/** `/welcome`: the first steps after the setup (Task 4), for owners alone
 *  (`backup.manage`); anyone else finds nothing here. */
export const welcomeRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/welcome',
  loader: async ({ context }) => {
    requirePermission(context.me, 'backup.manage')
    await WelcomePage.preload?.()
  },
  component: function WelcomeRoute() {
    const { me } = welcomeRoute.useRouteContext()
    return <WelcomePage me={me} />
  },
})
