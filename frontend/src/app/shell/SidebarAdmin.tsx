import { Link } from '@tanstack/react-router'
import {
  ArrowLeft,
  Bot,
  CalendarCog,
  Cpu,
  DatabaseBackup,
  Eye,
  History,
  LayoutGrid,
  LogIn,
  MessageCircleMore,
  Plug,
  ScrollText,
  Server,
  Shield,
  StickyNote,
  Tags,
  UserRound,
  UsersRound,
} from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePendingCount } from '@/features/admin/users/queries'
import { useMe, usePermission } from '@/features/auth/queries'
import { CountBadge } from '@/features/shared/CountBadge'
import { badgeCount } from '@/lib/format'
import { adminThemes, type AdminLink } from './nav'
import { navLinkActive, navLinkClass } from './navStyles'
import { SectionHeading } from './SectionHeading'

const ICONS: Record<AdminLink['to'], typeof UserRound> = {
  '/admin/users': UserRound,
  '/admin/sign-in': LogIn,
  '/admin/groups': UsersRound,
  '/admin/tags': Tags,
  '/admin/audit': History,
  '/admin/dm-inspect': Eye,
  '/admin/ai': Cpu,
  '/admin/assistant': MessageCircleMore,
  '/admin/agents': Bot,
  '/admin/skills': ScrollText,
  '/admin/calendar': CalendarCog,
  '/admin/whiteboards': StickyNote,
  '/admin/integrations': Plug,
  '/admin/backup': DatabaseBackup,
  '/admin/system': Server,
}

/** The number of self-registered accounts awaiting approval (asked only by those who
 *  may approve them). */
function PendingBadge() {
  const { t } = useTranslation()
  const count = usePendingCount(true)
  if (count === 0) return null
  return (
    <CountBadge className="ml-auto" label={t('users.pending.navCount', { count })}>
      {badgeCount(count)}
    </CountBadge>
  )
}

/** The way into the administration, at the foot of the sidebar. */
export function AdminEntry() {
  const { t } = useTranslation()
  const approves = usePermission('user.manage')
  return (
    <Link to="/admin" data-area-start className={navLinkClass}>
      <Shield className="size-4 shrink-0" aria-hidden />
      {t('nav.admin')}
      {approves && <PendingBadge />}
    </Link>
  )
}

/** Where the way back leads: a page of the app, as its address held it. */
export interface Place {
  pathname: string
  search: Record<string, unknown>
  hash: string
}

/** Within `/admin` the sidebar is the administration's: the way back, then every page
 *  one may open, by theme. */
export function AdminNav({ back }: { back: Place }) {
  const { t } = useTranslation()
  const themes = adminThemes(useMe())
  return (
    <>
      <div className="pt-3">
        <Link
          to={back.pathname}
          search={back.search as never}
          hash={back.hash}
          className={navLinkClass}
        >
          <ArrowLeft className="size-4 shrink-0" aria-hidden />
          {t('nav.backToApp')}
        </Link>
      </div>
      <h2
        data-area-start
        tabIndex={-1}
        className="flex items-center gap-2 px-2 pt-4 pb-1 text-sm font-semibold"
      >
        <Shield className="size-4 shrink-0" aria-hidden />
        {t('nav.admin')}
      </h2>
      {/* The overview of every page one may open (plan Schlusspaket Task 8). */}
      <Link
        to="/admin"
        activeOptions={{ exact: true }}
        className={navLinkClass}
        activeProps={navLinkActive}
      >
        <LayoutGrid className="size-4 shrink-0" aria-hidden />
        {t('nav.adminOverview')}
      </Link>
      {themes.map(({ theme, links }) => (
        <div key={theme}>
          <SectionHeading as="h3">{t(`nav.adminThemes.${theme}`)}</SectionHeading>
          <ul className="flex flex-col gap-0.5">
            {links.map((link) => {
              const Icon = ICONS[link.to]
              return (
                <li key={link.to}>
                  <Link to={link.to} className={navLinkClass} activeProps={navLinkActive}>
                    <Icon className="size-4 shrink-0" aria-hidden />
                    <span className="truncate">{t(link.labelKey)}</span>
                    {link.to === '/admin/users' && <PendingBadge />}
                  </Link>
                </li>
              )
            })}
          </ul>
        </div>
      ))}
    </>
  )
}
