import { Link } from '@tanstack/react-router'
import { CalendarDays, LayoutDashboard, Mail, SquareKanban, UsersRound } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useReadsMail } from '@/features/mail/queries'
import { useSeesPeople } from '@/features/people/queries'
import { useTicketCount } from '@/features/tickets/queries'
import { CountBadge } from '@/features/shared/CountBadge'
import { badgeCount } from '@/lib/format'
import { navLinkActive, navLinkClass } from './navStyles'
import { SectionHeading } from './SectionHeading'

/** "Work" (spec 6.2): the tickets, with how many unfinished ones are mine, my board
 *  across spaces (plan M4b), the calendar (plan M10), e-mail while she reads a
 *  mailbox (plan M11 task 16) and the team's profiles for everyone but guests. */
export function WorkSection() {
  const { t } = useTranslation()
  const count = useTicketCount()
  const readsMail = useReadsMail()
  const seesPeople = useSeesPeople()
  return (
    <>
      <SectionHeading>{t('nav.work')}</SectionHeading>
      <ul className="flex flex-col gap-0.5">
        <li>
          <Link to="/tickets" className={navLinkClass} activeProps={navLinkActive}>
            <SquareKanban className="size-4 shrink-0" aria-hidden />
            <span className="flex-1">{t('nav.tickets')}</span>
            {count > 0 && (
              <CountBadge label={t('tickets.sidebar.count', { count })}>
                {badgeCount(count)}
              </CountBadge>
            )}
          </Link>
        </li>
        <li>
          <Link to="/my-board" className={navLinkClass} activeProps={navLinkActive}>
            <LayoutDashboard className="size-4 shrink-0" aria-hidden />
            <span className="flex-1">{t('nav.myBoard')}</span>
          </Link>
        </li>
        <li>
          <Link to="/calendar" className={navLinkClass} activeProps={navLinkActive}>
            <CalendarDays className="size-4 shrink-0" aria-hidden />
            <span className="flex-1">{t('nav.calendar')}</span>
          </Link>
        </li>
        {readsMail && (
          <li>
            <Link to="/mail" className={navLinkClass} activeProps={navLinkActive}>
              <Mail className="size-4 shrink-0" aria-hidden />
              <span className="flex-1">{t('nav.mail')}</span>
            </Link>
          </li>
        )}
        {seesPeople && (
          <li>
            <Link to="/team" className={navLinkClass} activeProps={navLinkActive}>
              <UsersRound className="size-4 shrink-0" aria-hidden />
              <span className="flex-1">{t('nav.team')}</span>
            </Link>
          </li>
        )}
      </ul>
    </>
  )
}
