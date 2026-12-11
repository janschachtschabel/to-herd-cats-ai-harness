import { createRoute, lazyRouteComponent } from '@tanstack/react-router'
import { appRoute } from './base'
import { driveConnectedSearch, mailSearch } from './search'

// E-mail (plan M11 task 16): the mail page and where Gmail's consent comes back to.
// Each its own chunk, as every page.
const MailPage = lazyRouteComponent(() => import('@/features/mail/inbox/MailPage'), 'MailPage')
const ConnectedPage = lazyRouteComponent(
  () => import('@/features/mail/mailboxes/ConnectedPage'),
  'ConnectedPage',
)

/** The mailboxes she reads: `mailbox`, `mail`, `draft`, `q` and `view` in the address. */
const mailRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/mail',
  validateSearch: mailSearch,
  loader: () => MailPage.preload?.(),
  component: function MailRoute() {
    const search = mailRoute.useSearch()
    const navigate = mailRoute.useNavigate()
    return <MailPage search={search} onNavigate={(next) => void navigate({ search: next })} />
  },
})

/** Google's consent for Gmail comes back here with `status` (`connectors/rules.py`). */
const mailConnectedRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/mail/connected',
  validateSearch: driveConnectedSearch,
  loader: () => ConnectedPage.preload?.(),
  component: function MailConnectedRoute() {
    const { status } = mailConnectedRoute.useSearch()
    return <ConnectedPage status={status} />
  },
})

export const mailRoutes = [mailRoute, mailConnectedRoute]
