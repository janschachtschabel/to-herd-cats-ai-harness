import { Link, type LinkProps } from '@tanstack/react-router'
import type { LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { navLinkActive, navLinkClass } from '../navStyles'
import type { NavItem } from './NavGroup'

/** The entry of one of the app's own pages: its icon, its name, maybe a count. */
export function pageItem(
  to: NonNullable<LinkProps['to']>,
  Icon: LucideIcon,
  label: string,
  { badge, waiting }: { badge?: ReactNode; waiting?: boolean } = {},
): NavItem {
  return {
    key: to,
    path: to,
    waiting,
    link: (
      <Link to={to} className={navLinkClass} activeProps={navLinkActive}>
        <Icon className="size-4 shrink-0" aria-hidden />
        <span className="flex-1 truncate">{label}</span>
        {badge}
      </Link>
    ),
  }
}
