import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { AgentBadge } from '@/features/agents/AgentBadge'
import { errorMessage } from '@/lib/errors'
import { formatDateTime } from '@/lib/format'
import { useDecideProposal, type EventProposal } from './queries'
import { isLong, proposalRule, proposalWhen } from './words'

/** The proposal's text, folded to a few lines when long, opened on demand. */
function Description({ text }: { text: string }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const id = useId()
  const long = isLong(text)
  return (
    <div>
      <p id={id} className={`whitespace-pre-line ${long && !open ? 'line-clamp-3' : ''}`}>
        {text}
      </p>
      {long && (
        <Button
          variant="link"
          size="sm"
          className="h-auto p-0"
          aria-expanded={open}
          aria-controls={id}
          onClick={() => setOpen(!open)}
        >
          {t(open ? 'calendar.proposals.less' : 'calendar.proposals.more')}
        </Button>
      )}
    </div>
  )
}

/** Who accepting invites: their count, their names on demand. */
function Invitees({ attendees }: { attendees: EventProposal['attendees'] }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const id = useId()
  return (
    <div>
      <Button
        variant="link"
        size="sm"
        className="h-auto p-0"
        aria-expanded={open}
        aria-controls={id}
        onClick={() => setOpen(!open)}
      >
        {t('calendar.proposals.invitees', { count: attendees.length })}
      </Button>
      {open && (
        <ul id={id} className="ml-4 list-disc">
          {attendees.map((a) => (
            <li key={`${a.type}:${a.id}`}>{a.name ?? t('calendar.proposals.unknownInvitee')}</li>
          ))}
        </ul>
      )}
    </div>
  )
}

/** An agent's proposal of an event (plan M10 task 19), drawn apart from events (a
 *  dashed edge): all that accepting makes as hers (what, when, how it repeats, where,
 *  its text, the private mark, who is invited) and when it was proposed; she accepts
 *  it or rejects it, each at the version read. Only she is ever shown it. */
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
  const rule = proposalRule(proposal, i18n.language, t)
  return (
    <article
      aria-label={t('calendar.proposals.card', { title: proposal.title })}
      className="flex flex-col gap-1 rounded-md border border-dashed border-primary/60 p-3 text-sm"
    >
      <p className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
        {t('calendar.proposals.label')} <AgentBadge />
        <time dateTime={proposal.created_at}>
          {t('calendar.proposals.proposedAt', {
            at: formatDateTime(proposal.created_at, i18n.language, zone),
          })}
        </time>
      </p>
      <p className="font-medium">{proposal.title}</p>
      <p className="text-muted-foreground">
        <time dateTime={proposal.starts_at}>{proposalWhen(proposal, i18n.language, zone)}</time>
        {' · '}
        {calendar}
        {proposal.location && ` · ${proposal.location}`}
      </p>
      {rule && <p className="text-muted-foreground">{rule}</p>}
      {proposal.visibility === 'private' && (
        <p className="text-muted-foreground">{t('calendar.proposals.private')}</p>
      )}
      {proposal.description && <Description text={proposal.description} />}
      {proposal.attendees.length > 0 && <Invitees attendees={proposal.attendees} />}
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
