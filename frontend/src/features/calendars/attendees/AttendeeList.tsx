import { Mail, UserRound } from 'lucide-react'
import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { AgentBadge } from '@/features/agents/AgentBadge'
import type { Draft } from './draft'

/** The attendees with their answers. An address outside the system is „nicht
 *  zugestellt“: nothing here sends it an invitation (decision 7; `Attendees` offers
 *  the event's `.ics` to pass on); in a two-way linked Google calendar Google invites
 *  it, „wird über Google zugestellt“ until the round sent it (M10b-C-2), then „über
 *  Google zugestellt“. */
export function AttendeeList({ attendees }: { attendees: Draft[] }) {
  const { t } = useTranslation()
  const headingId = useId()
  return (
    <section className="flex flex-col gap-2">
      <h3 id={headingId} className="text-sm font-medium">
        {t('calendar.attendees.title')}
      </h3>
      {attendees.length === 0 ? (
        <p className="text-sm text-muted-foreground">{t('calendar.attendees.none')}</p>
      ) : (
        <ul aria-labelledby={headingId} className="flex flex-col gap-1.5">
          {attendees.map((attendee) => (
            <li key={`${attendee.type}:${attendee.id ?? attendee.email}`} className="text-sm">
              <AttendeeLine attendee={attendee} />
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function AttendeeLine({ attendee }: { attendee: Draft }) {
  const { t } = useTranslation()
  const Icon = attendee.type === 'email' ? Mail : UserRound
  return (
    <div className="flex flex-col">
      <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5">
        <Icon className="size-4 text-muted-foreground" aria-hidden />
        <span className="font-medium">{attendee.name || attendee.email}</span>
        {attendee.type === 'email' && attendee.name && (
          <span className="text-muted-foreground">{attendee.email}</span>
        )}
        {attendee.type === 'agent' && <AgentBadge of="agent" />}
        <span className="sr-only">({t(`calendar.attendees.kinds.${attendee.type}`)})</span>
        {attendee.role === 'optional' && (
          <span className="text-muted-foreground">· {t('calendar.attendees.roles.optional')}</span>
        )}
        {attendee.response && (
          <span className="text-muted-foreground">
            · {t(`calendar.attendees.responses.${attendee.response}`)}
          </span>
        )}
      </div>
      {attendee.delivery === 'not_sent' && (
        <p className="ml-6 text-xs text-muted-foreground">
          <span className="font-medium text-foreground">{t('calendar.attendees.notSent')}</span>
          {' – '}
          {t('calendar.attendees.notSentHint')}
        </p>
      )}
      {attendee.delivery === 'pending' && (
        <p className="ml-6 text-xs text-muted-foreground">
          <span className="font-medium text-foreground">{t('calendar.attendees.pending')}</span>
          {' – '}
          {t('calendar.attendees.pendingHint')}
        </p>
      )}
      {attendee.delivery === 'provider' && (
        <p className="ml-6 text-xs text-muted-foreground">
          <span className="font-medium text-foreground">{t('calendar.attendees.byProvider')}</span>
          {' – '}
          {t('calendar.attendees.byProviderHint')}
        </p>
      )}
    </div>
  )
}
