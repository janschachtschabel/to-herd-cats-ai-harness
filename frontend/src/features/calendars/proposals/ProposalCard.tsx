import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { AgentBadge } from '@/features/agents/AgentBadge'
import { errorMessage } from '@/lib/errors'
import { formatDateTime, formatDay } from '@/lib/format'
import { useDecideProposal, type EventProposal } from './queries'

/** When the proposed event takes place: its days when all-day (they float, the same
 *  in every zone), else its start and end in the viewer's zone. */
function proposalWhen(proposal: EventProposal, locale: string, zone: string): string {
  if (proposal.all_day && proposal.first_day) {
    const first = formatDay(proposal.first_day, locale)
    const last = proposal.last_day ?? proposal.first_day
    return last === proposal.first_day ? first : `${first} – ${formatDay(last, locale)}`
  }
  const starts = formatDateTime(proposal.starts_at, locale, zone)
  return `${starts} – ${formatDateTime(proposal.ends_at, locale, zone)}`
}

/** An agent's proposal of an event (plan M10 task 19), drawn apart from events (a
 *  dashed edge): what, when and where; she accepts it (the event is made as hers) or
 *  rejects it, each at the version read. Only she is ever shown it. */
export function ProposalCard({
  proposal,
  zone,
  calendar,
}: {
  proposal: EventProposal
  zone: string
  calendar: string
}) {
  const { t, i18n } = useTranslation()
  const decide = useDecideProposal()
  return (
    <article
      aria-label={t('calendar.proposals.card', { title: proposal.title })}
      className="flex flex-col gap-1 rounded-md border border-dashed border-primary/60 p-3 text-sm"
    >
      <p className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
        {t('calendar.proposals.label')} <AgentBadge />
      </p>
      <p className="font-medium">{proposal.title}</p>
      <p className="text-muted-foreground">
        <time dateTime={proposal.starts_at}>{proposalWhen(proposal, i18n.language, zone)}</time>
        {' · '}
        {calendar}
        {proposal.location && ` · ${proposal.location}`}
      </p>
      <div className="mt-1 flex gap-2">
        <Button
          size="sm"
          disabled={decide.isPending}
          onClick={() => decide.mutate({ proposal, decision: 'accept' })}
        >
          {t('calendar.proposals.accept')}
        </Button>
        <Button
          size="sm"
          variant="outline"
          disabled={decide.isPending}
          onClick={() => decide.mutate({ proposal, decision: 'reject' })}
        >
          {t('calendar.proposals.reject')}
        </Button>
      </div>
      {decide.isError && (
        <p role="alert" className="text-destructive">
          {errorMessage(t, decide.error)}
        </p>
      )}
    </article>
  )
}
