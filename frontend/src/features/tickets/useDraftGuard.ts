import { useTranslation } from 'react-i18next'
import { useLeaveGuard, type Step } from '@/features/wiki/editor/useLeaveGuard'

/** Whether a step in the app leaves the same ticket open: the board's filters change beside
 *  it, a comment of it is opened. */
const keepsTicket = ({ current, next }: Step) =>
  next.pathname === current.pathname && ticketOf(next) === ticketOf(current)

const ticketOf = ({ search }: Step['next']) => (search as { ticket?: number }).ticket

/** Asks before a text begun in a ticket is thrown away by leaving it or opening another. */
export function useDraftGuard(dirty: boolean): void {
  const { t } = useTranslation()
  useLeaveGuard(dirty, () => t('tickets.view.leaveConfirm'), { stays: keepsTicket })
}
