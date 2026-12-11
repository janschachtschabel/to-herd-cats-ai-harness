import { useTranslation } from 'react-i18next'
import { calendarLabel, type CalendarInfo } from '../display'
import { ProposalCard } from './ProposalCard'
import { useProposals } from './queries'

/** One's open proposals in the view's range (plan M10 task 19), above the view: nothing
 *  while none are open (or they cannot be read). */
export function ProposalStrip({
  range,
  zone,
  calendars,
}: {
  range: { from: string; to: string }
  zone: string
  calendars: ReadonlyMap<string, CalendarInfo>
}) {
  const { t } = useTranslation()
  const proposals = useProposals(range)
  const items = proposals.data ?? []
  if (items.length === 0) return null
  return (
    <section aria-labelledby="calendar-proposals" className="mb-3 flex flex-col gap-2">
      <h3 id="calendar-proposals" className="text-sm font-medium">
        {t('calendar.proposals.title', { count: items.length })}
      </h3>
      <div className="grid gap-2 sm:grid-cols-2">
        {items.map((proposal) => (
          <ProposalCard
            key={proposal.id}
            proposal={proposal}
            zone={zone}
            calendar={calendarLabel(t, calendars.get(proposal.calendar_id))}
          />
        ))}
      </div>
    </section>
  )
}
