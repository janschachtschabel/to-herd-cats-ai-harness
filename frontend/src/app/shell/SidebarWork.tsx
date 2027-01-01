import {
  CalendarDays,
  LayoutDashboard,
  Mail,
  SquareKanban,
  StickyNote,
  UsersRound,
} from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useMe } from '@/features/auth/queries'
import { useReadsMail } from '@/features/mail/queries'
import { useSeesPeople } from '@/features/people/queries'
import { CountBadge } from '@/features/shared/CountBadge'
import { useTicketCount } from '@/features/tickets/queries'
import { badgeCount } from '@/lib/format'
import { NavGroup } from './groups/NavGroup'
import { pageItem } from './groups/pageItem'

/** "Work" (spec 6.2): the tickets, with how many unfinished ones are mine, my board
 *  across spaces (plan M4b), the whiteboards while they are switched on, the calendar (plan M10), e-mail while she reads a
 *  mailbox (plan M11 task 16) and the team's profiles for everyone but guests. */
export function WorkSection() {
  const { t } = useTranslation()
  const count = useTicketCount()
  const readsMail = useReadsMail()
  const seesPeople = useSeesPeople()
  const boards = useMe()?.permissions.includes('board.use')
  const badge = count > 0 && (
    <CountBadge label={t('tickets.sidebar.count', { count })}>{badgeCount(count)}</CountBadge>
  )
  const items = [
    pageItem('/tickets', SquareKanban, t('nav.tickets'), { badge }),
    pageItem('/my-board', LayoutDashboard, t('nav.myBoard')),
    ...(boards ? [pageItem('/whiteboards', StickyNote, t('nav.boards'))] : []),
    pageItem('/calendar', CalendarDays, t('nav.calendar')),
    ...(readsMail ? [pageItem('/mail', Mail, t('nav.mail'))] : []),
    ...(seesPeople ? [pageItem('/team', UsersRound, t('nav.people'))] : []),
  ]
  return <NavGroup id="work" label={t('nav.work')} parts={[{ key: 'all', items }]} />
}
