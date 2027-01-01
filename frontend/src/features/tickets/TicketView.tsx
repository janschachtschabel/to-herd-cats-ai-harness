import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { AgentBadge } from '@/features/agents/AgentBadge'
import { DriveLinks } from '@/features/drive/links/DriveLinks'
import { ticketTarget } from '@/features/drive/target'
import { useMe } from '@/features/auth/queries'
import { MailRefs } from '@/features/mail/refs/MailRefs'
import { DiscussionPanel } from '@/features/messaging/discussion/DiscussionPanel'
import { useNoteOpened } from '@/features/quick/recent'
import { Breadcrumbs } from '@/features/shared/Breadcrumbs'
import { useSpace } from '@/features/spaces/queries'
import { useSpaceName } from '@/features/spaces/useSpaceName'
import { ViaToken } from '@/features/tokens/ViaToken'
import type { Ticket } from '@/lib/api'
import { cn } from '@/lib/utils'
import { ticketAbilities } from './abilities'
import { KindLabel } from './parts'
import { useTicketThread } from './queries'
import { TicketChildren } from './TicketChildren'
import { TicketDescription, TicketTitle } from './TicketText'
import { TicketFields } from './TicketFields'

/** The fields right of the text on a wide page. */
const BESIDE_TEXT = 'lg:col-start-2 lg:row-span-2 lg:row-start-1 lg:self-start'

/** A ticket: title and description (Markdown), its fields on the right, its children,
 *  and under them, beside the fields, its
 *  discussion with the grey timeline (on a phone after the fields). What one may change comes from the
 *  space's `my_role` only; until the space is known, nothing is offered. `beside` the
 *  board it is one column, whatever the window's width, and its key stands alone. */
export function TicketView({
  ticket,
  thread,
  message,
  beside = false,
}: {
  ticket: Ticket
  thread?: string
  message?: string
  beside?: boolean
}) {
  const { t } = useTranslation()
  const me = useMe()
  useNoteOpened('ticket', ticket.id)
  const space = useSpace(ticket.space_id)
  const spaceName = useSpaceName()
  const role = space.data?.my_role
  const abilities = ticketAbilities(role)
  const conversation = useTicketThread(ticket.number)

  return (
    <article aria-labelledby="ticket-title" className="flex flex-col gap-6">
      <div>
        <div className="mb-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
          {beside ? (
            <span className="font-mono">{ticket.key}</span>
          ) : (
            <Breadcrumbs
              label={t('tickets.view.breadcrumbs')}
              current={<span className="font-mono">{ticket.key}</span>}
            >
              <Link to="/tickets" activeOptions={{ exact: true }}>
                {t('tickets.title')}
              </Link>
              {space.data && (
                <Link to="/spaces/$spaceId/board" params={{ spaceId: space.data.id }}>
                  {spaceName(space.data)}
                </Link>
              )}
            </Breadcrumbs>
          )}
          <KindLabel kind={ticket.kind} />
          {ticket.via_token && (
            <>
              <AgentBadge />
              <ViaToken name={ticket.via_token} />
            </>
          )}
        </div>
        <TicketTitle ticket={ticket} editable={abilities.edit} heading={beside ? 'h2' : 'h1'} />
      </div>
      <div
        className={cn(
          'grid gap-6',
          !beside &&
            'lg:grid-cols-[minmax(0,1fr)_18rem] lg:grid-rows-[auto_1fr] 2xl:grid-cols-[minmax(0,1fr)_24rem]',
        )}
      >
        <div className="flex min-w-0 flex-col gap-6">
          <TicketDescription ticket={ticket} editable={abilities.edit} />
          <TicketChildren ticket={ticket} />
          <DriveLinks
            target={ticketTarget(ticket.number, ticket.space_id)}
            role={role}
            editable={abilities.edit}
          />
          <MailRefs ticketNumber={ticket.number} />
        </div>
        <TicketFields
          ticket={ticket}
          abilities={abilities}
          meId={me?.user.id}
          className={beside ? undefined : BESIDE_TEXT}
        />
        <DiscussionPanel
          conversation={conversation}
          spaceRole={role}
          title={t('tickets.discussion.title')}
          emptyText={t('tickets.discussion.empty')}
          composerLabel={t('tickets.discussion.composer')}
          thread={thread}
          highlight={message}
          className="max-h-[70dvh] min-h-64 min-w-0 self-start"
        />
      </div>
    </article>
  )
}
