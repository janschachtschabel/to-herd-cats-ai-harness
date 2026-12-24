import { createRoute, lazyRouteComponent } from '@tanstack/react-router'
import { appRoute } from './base'

// The team and one person's profile, each its own chunk, as every page.
const TeamPage = lazyRouteComponent(() => import('@/features/people/TeamPage'), 'TeamPage')
const PersonPage = lazyRouteComponent(() => import('@/features/people/PersonPage'), 'PersonPage')

const teamRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/team',
  component: TeamPage,
})

const personRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/team/$personId',
  loader: () => PersonPage.preload?.(),
  component: function PersonRoute() {
    const { personId } = personRoute.useParams()
    return <PersonPage key={personId} personId={personId} />
  },
})

export const peopleRoutes = [teamRoute, personRoute]
