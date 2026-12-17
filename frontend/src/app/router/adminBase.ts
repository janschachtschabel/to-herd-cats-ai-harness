import { createRoute, notFound, Outlet } from '@tanstack/react-router'
import { adminLinks } from '@/app/shell/nav'
import { hasPermission } from '@/features/auth/queries'
import type { Me, Permission } from '@/lib/api'
import { appRoute } from './base'

/** A page someone without the right must not even learn exists: not found. */
export function requirePermission(me: Me, permission: Permission): void {
  if (!hasPermission(me, permission)) throw notFound()
}

/** `/admin`: found only by someone with at least one of its pages. */
export const adminRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/admin',
  loader: ({ context }) => {
    if (adminLinks(context.me).length === 0) throw notFound()
  },
  component: Outlet,
})
