import { useTranslation } from 'react-i18next'
import { AnswerButtons } from '@/features/calendars/attendees/AnswerButtons'
import { InvitationMoved, useAnswerInvitation } from '@/features/calendars/attendees/queries'
import { useViewerZone } from '@/features/calendars/zone'
import { PAUSED_BY_PERSON } from '@/features/calendars/accounts/state'
import { isoToZoned, viewerZone } from '@/features/automations/zoned'
import type { CalendarSearch } from '@/features/calendars/search'
import type { ActivityCalendarEvent, ActivityEntry } from '@/lib/api'
import { codeText, errorMessage } from '@/lib/errors'
import { formatDateTime, formatDay } from '@/lib/format'

const ANSWERS = ['needs_action', 'accepted', 'tentative', 'declined'] as const

/** An invitation (or what changed about it since) or replies to one's own event (plan
 *  M10 task 4), or a reminder of an occurrence (task 6): the event by title. The server
 *  lists the entry only while the person sees the event, and sends no title for a
 *  private event she does not attend (`redacted`): then it is named as such. */
export function CalendarSentence({ entry }: { entry: ActivityEntry }) {
  const { t } = useTranslation()
  const event = entry.calendar_event
  if (!event) return <>{t(`activity.reasons.${entry.reason}`)}</>
  const title = event.title ?? ''
  if (entry.reason === 'event_reminder') {
    return (
      <>
        {event.redacted ? t('activity.reminder.private') : t('activity.reminder.soon', { title })}
      </>
    )
  }
  if (entry.reason === 'invite_reply') return <>{t('activity.invitation.replied', { title })}</>
  return (
    <>
      {event.cancelled
        ? t('activity.invitation.cancelled', { title })
        : t('activity.invitation.invited', { title })}
    </>
  )
}

/** Where „Öffnen“ leads for a calendar entry (review M10a-C-8): an event to its day in
 *  the calendar (in `zone`, the calendar's; an all-day one its floating day), a
 *  reminder to the occurrence it reminds of; a paused subscription to its space's
 *  calendar with the subscription's dialog. Null for any other entry. */
export function calendarTarget(entry: ActivityEntry, zone: string): CalendarSearch | null {
  const subscription = entry.calendar_subscription
  if (entry.reason === 'calendar_paused' && subscription)
    return { space: subscription.space_id, subscription: subscription.calendar_id }
  // A proposal (task 19): the day it would take place, where the calendar offers it.
  const proposal = entry.event_proposal
  if (proposal) {
    const date = proposal.all_day
      ? proposal.starts_at.slice(0, 10)
      : isoToZoned(proposal.starts_at, zone).date
    return { view: 'day', date }
  }
  const event = entry.calendar_event
  if (!event) return null
  const starts = event.occurs_at ?? event.starts_at
  const date = event.all_day ? starts.slice(0, 10) : isoToZoned(starts, zone).date
  return {
    view: 'day',
    date,
    event: event.id,
    ...(event.occurs_at ? { occurrence: event.occurs_at } : {}),
  }
}

/** When the event begins (an all-day event: its day; a reminder: the occurrence it
 *  reminds of; a proposal, task 19: when its event would) and the person's own answer;
 *  an invitation to an event that still takes place offers the answers. An all-day day
 *  floats: the server names it at 00:00 UTC (a reminder's `occurs_at` too), the same
 *  day in every zone. A time is shown in the calendar's zone (the person's own,
 *  M10a-C-3), named when the browser's differs. */
export function CalendarDetails({ entry }: { entry: ActivityEntry }) {
  const { t, i18n } = useTranslation()
  const zone = useViewerZone()
  const whenOf = (starts: string, allDay: boolean) => {
    const time = formatDateTime(starts, i18n.language, zone)
    if (allDay) return formatDay(starts.slice(0, 10), i18n.language)
    return zone === viewerZone() ? time : t('activity.zoned', { when: time, zone })
  }
  const proposal = entry.event_proposal
  if (proposal)
    return (
      <p className="mt-0.5 text-sm text-muted-foreground">
        <time dateTime={proposal.starts_at}>{whenOf(proposal.starts_at, proposal.all_day)}</time>
      </p>
    )
  const event = entry.calendar_event
  if (!event) return null
  const starts = event.occurs_at ?? event.starts_at
  const when = whenOf(starts, event.all_day)
  const answer = (ANSWERS as readonly string[]).includes(event.response ?? '')
    ? t(`activity.invitation.answers.${event.response}`)
    : null
  return (
    <>
      <p className="mt-0.5 text-sm text-muted-foreground">
        <time dateTime={starts}>{when}</time>
        {answer && !event.cancelled && (
          <>
            {' · '}
            {t('activity.invitation.answer', { answer })}
          </>
        )}
      </p>
      {entry.reason === 'invitation' && !event.cancelled && <InvitationAnswer event={event} />}
    </>
  )
}

/** Answering from the activity view (plan M10 task 11): the event is read for its
 *  version first, and not answered if it moved since the entry showed it. */
function InvitationAnswer({ event }: { event: ActivityCalendarEvent }) {
  const { t } = useTranslation()
  const answer = useAnswerInvitation()
  const current = ANSWERS.find((a) => a !== 'needs_action' && a === event.response)
  return (
    <div className="mt-2 flex flex-col gap-1">
      <AnswerButtons
        current={current}
        pending={answer.isPending}
        onAnswer={(response) => answer.mutate({ event, response })}
      />
      {answer.isError && (
        <p role="alert" className="text-sm text-destructive">
          {answer.error instanceof InvitationMoved
            ? t('calendar.answer.moved')
            : errorMessage(t, answer.error)}
        </p>
      )}
    </div>
  )
}

const PROVIDERS: Readonly<Record<string, string>> = { google: 'Google', caldav: 'CalDAV' }

/** A linked calendar account that needs its person (plan M10 task 13c): to connect it
 *  again (her access refused, its app moved, or a consent from another account than
 *  the first, task 14), its syncing failing, a linked
 *  calendar too large or gone at its provider (task 14 review), or changes of hers that lost against the provider's version
 *  (kept for her). An account paused since (by her, or for her: the switch, her
 *  standing) says so, never that it is synced again (M10b-C-3). The server sends ids,
 *  the state, a code and counts only. */
export function SyncSentence({ entry }: { entry: ActivityEntry }) {
  const { t } = useTranslation()
  const account = entry.calendar_account
  if (!account) return <>{t('activity.reasons.calendar_sync')}</>
  const provider = PROVIDERS[account.provider] ?? account.provider
  if (account.state === 'needs_reconnect') {
    if (account.last_code === 'calendar_sync.origin_moved')
      return <>{t('activity.sync.movedReconnect', { provider })}</>
    if (account.last_code === 'calendar_sync.identity_changed')
      return <>{t('activity.sync.otherAccount', { provider })}</>
    if (account.last_code === 'calendar_sync.credential_unreadable')
      return <>{t('activity.sync.unreadableReconnect', { provider })}</>
    return <>{t('activity.sync.reconnect', { provider })}</>
  }
  if (account.state === 'failing') return <>{t('activity.sync.failing', { provider })}</>
  if (account.state === 'paused') {
    return account.last_code === PAUSED_BY_PERSON ? (
      <>{t('activity.sync.pausedByMe', { provider })}</>
    ) : (
      <>{t('activity.sync.paused', { provider })}</>
    )
  }
  if (account.too_large > 0) return <>{t('activity.sync.tooLarge', { provider })}</>
  if (account.gone > 0) return <>{t('activity.sync.gone', { provider })}</>
  if (account.conflicts > 0)
    return <>{t('activity.sync.conflicts', { count: account.conflicts, provider })}</>
  return <>{t('activity.sync.fine', { provider })}</>
}

/** Why a failing account's last round failed, worded by its code (never the
 *  provider's own words); nothing for a code without a text. */
export function SyncDetails({ entry }: { entry: ActivityEntry }) {
  const { t } = useTranslation()
  const account = entry.calendar_account
  const code = account?.state === 'failing' ? account.last_code : null
  const text = code ? codeText(t, code) : ''
  if (!text) return null
  return <p className="mt-0.5 text-sm text-muted-foreground">{text}</p>
}
