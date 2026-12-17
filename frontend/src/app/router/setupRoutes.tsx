import { createRoute, lazyRouteComponent, redirect } from '@tanstack/react-router'
import { meQuery } from '@/features/auth/queries'
import { setupQuery } from '@/features/setup/queries'
import { rootRoute } from './base'

// The setup wizard (plan Einrichtungsassistent, Task 3): its own chunk, before the
// sign-in, shown only while the server says the installation is open.
const SetupPage = lazyRouteComponent(() => import('@/features/setup/SetupPage'), 'SetupPage')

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
    return <SetupPage onDone={() => void navigate({ to: '/spaces' })} />
  },
})
