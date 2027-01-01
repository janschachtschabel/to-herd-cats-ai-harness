import { createRoute, lazyRouteComponent } from '@tanstack/react-router'
import { appRoute } from './base'

const AllBoards = lazyRouteComponent(() => import('@/features/boards/AllBoards'), 'AllBoards')

/** All whiteboards across spaces; a single one opens in its space (`spaceRoutes`). */
export const boardRoutes = [
  createRoute({ getParentRoute: () => appRoute, path: '/whiteboards', component: AllBoards }),
]
