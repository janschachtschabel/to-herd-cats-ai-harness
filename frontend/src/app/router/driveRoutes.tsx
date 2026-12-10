import { createRoute, lazyRouteComponent } from '@tanstack/react-router'
import { appRoute } from './base'
import { driveConnectedSearch, driveSearchSearch } from './search'

// Google Drive (plan M11 task 7): where the consent comes back to, and the search's
// own section. Each its own chunk, as every page.
const ConnectedPage = lazyRouteComponent(
  () => import('@/features/drive/accounts/ConnectedPage'),
  'ConnectedPage',
)
const DriveSearchPage = lazyRouteComponent(
  () => import('@/features/drive/search/DriveSearchPage'),
  'DriveSearchPage',
)

/** Google's consent comes back here with `status` (`connectors/rules.py`). */
const driveConnectedRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/drive/connected',
  validateSearch: driveConnectedSearch,
  loader: () => ConnectedPage.preload?.(),
  component: function DriveConnectedRoute() {
    const { status } = driveConnectedRoute.useSearch()
    return <ConnectedPage status={status} />
  },
})

/** Google Drive searched below the linked folders one reads; `q` in the address. */
const driveSearchRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/drive/search',
  validateSearch: driveSearchSearch,
  loader: () => DriveSearchPage.preload?.(),
  component: function DriveSearchRoute() {
    const { q } = driveSearchRoute.useSearch()
    const navigate = driveSearchRoute.useNavigate()
    return (
      <DriveSearchPage
        key={q ?? ''}
        q={q ?? ''}
        onSearch={(next) => void navigate({ search: { q: next || undefined } })}
      />
    )
  },
})

export const driveRoutes = [driveConnectedRoute, driveSearchRoute]
