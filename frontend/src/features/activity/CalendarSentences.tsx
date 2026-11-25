import { useTranslation } from 'react-i18next'
import type { ActivityEntry } from '@/lib/api'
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

/** The day of an instant where the reader is, e.g. "24.11.2026". */
function localDay(value: string, locale: string): string {
  return new Intl.DateTimeFormat(locale, { dateStyle: 'medium' }).format(new Date(value))
}

/** When the event begins (an all-day event: its day; a reminder: the occurrence it
 *  reminds of) and the person's own answer. */
export function CalendarDetails({ entry }: { entry: ActivityEntry }) {
  const { t, i18n } = useTranslation()
  const event = entry.calendar_event
  if (!event) return null
  const starts = event.occurs_at ?? event.starts_at
  const when = !event.all_day
    ? formatDateTime(starts, i18n.language)
    : event.occurs_at
      ? localDay(event.occurs_at, i18n.language)
      : formatDay(event.starts_at.slice(0, 10), i18n.language)
  const answer = (ANSWERS as readonly string[]).includes(event.response ?? '')
    ? t(`activity.invitation.answers.${event.response}`)
    : null
  return (
    <p className="mt-0.5 text-sm text-muted-foreground">
      <time dateTime={starts}>{when}</time>
      {answer && !event.cancelled && (
        <>
          {' · '}
          {t('activity.invitation.answer', { answer })}
        </>
      )}
    </p>
  )
}
