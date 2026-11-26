import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { hasPermission, useMe } from '@/features/auth/queries'
import { ApiError } from '@/lib/api'
import { errorMessage } from '@/lib/errors'
import { AnswerButtons } from '../attendees/AnswerButtons'
import { Attendees } from '../attendees/Attendees'
import { eventIcsUrl, useAttendees, useRespond } from '../attendees/queries'
import { calendarLabel, eventTitle, occurrenceKey, whenText, type CalendarInfo } from '../display'
import type { Occurrence } from '../queries'
import { choicesFor, kindOf, targetOf, type Choice, type Opened } from './change'
import { EventEdit } from './EventEdit'
import { currentOf, timesMoved, type InWindow } from './live'
import { Reminders } from '../reminders/Reminders'
import { useDeleteEvent, useEvent } from './queries'
import { ScopeDialog } from './ScopeDialog'
import { Gone, Notes } from './ViewNotes'

/** An opened occurrence (plan M10 task 11): what one sees of it, its attendees and
 *  one's answer; with `calendar.write` in its space (from `my_role`) and full sight
 *  also changing and deleting. A redacted event, or one whose attendees answer 403
 *  `event.private`, offers no editing. Its times follow the event as it is refreshed
 *  (`found`: what the window holds of it now; M10a-C-1). */
export function EventView({
  occurrence,
  found = null,
  calendar,
  zone,
  onClose,
  onCloseAutoFocus,
}: {
  occurrence: Occurrence | null
  found?: InWindow
  calendar: CalendarInfo | undefined
  zone: string
  onClose: () => void
  /** Where the focus goes on closing (the dialog has no trigger to return to). */
  onCloseAutoFocus?: (event: Event) => void
}) {
  return (
    <Dialog open={occurrence !== null} onOpenChange={(open) => !open && onClose()}>
      {occurrence && (
        <DialogContent
          className="max-h-[90vh] overflow-y-auto sm:max-w-lg"
          onCloseAutoFocus={onCloseAutoFocus}
        >
          <OpenedEvent
            key={occurrenceKey(occurrence)}
            occurrence={occurrence}
            found={found}
            calendar={calendar}
            zone={zone}
            onClose={onClose}
          />
        </DialogContent>
      )}
    </Dialog>
  )
}

function OpenedEvent({
  occurrence: clicked,
  found,
  calendar,
  zone,
  onClose,
}: {
  occurrence: Occurrence
  found: InWindow
  calendar: CalendarInfo | undefined
  zone: string
  onClose: () => void
}) {
  const { t, i18n } = useTranslation()
  const me = useMe()
  // Editing works on the event as it was opened (R11-3): a refresh never remounts
  // the form; `round` re-keys it only when one reloads (a 409 or the notice).
  const [editing, setEditing] = useState<{
    opened: Opened
    occurrence: Occurrence
    round: number
  } | null>(null)
  const [deleting, setDeleting] = useState(false)
  const [reloaded, setReloaded] = useState(false)
  const event = useEvent(clicked.event_id)
  const stored = event.data
  const deleted = event.error instanceof ApiError && event.error.code === 'event.not_found'
  const current = deleted ? 'gone' : currentOf(clicked, stored, found)
  const occurrence = current === 'gone' ? clicked : current
  const series = useEvent(stored?.series_id ?? null)
  const attendees = useAttendees(stored?.id ?? null, {
    enabled: Boolean(stored && !stored.redacted),
  })
  const respond = useRespond()
  const remove = useDeleteEvent()

  const refused = attendees.error instanceof ApiError && attendees.error.code === 'event.private'
  const full = Boolean(stored && !stored.redacted && !refused)
  const canEdit = full && Boolean(calendar?.abilities?.write)
  const opened: Opened | null = stored
    ? { event: stored, series: series.data ?? null, occurrence: occurrence.recurrence_id }
    : null
  const kind = stored ? kindOf(stored) : 'single'
  const organises = stored?.organizer?.type === 'user' && stored.organizer.id === me?.user.id
  const choices: Choice[] = kind === 'override' && !series.data ? ['this'] : choicesFor(kind)
  const mine = attendees.data?.find((a) => a.type === 'user' && a.principal_id === me?.user.id)
  const cancelled = (stored?.status ?? occurrence.status) === 'cancelled'
  const title =
    stored && !stored.redacted
      ? stored.title?.trim() || t('calendar.event.untitled')
      : eventTitle(t, occurrence)

  if (current === 'gone') return <Gone title={title} onClose={onClose} />

  if (editing && opened) {
    const reload = (fresh: Opened, freshOccurrence: Occurrence, notice: boolean) => {
      setEditing({ opened: fresh, occurrence: freshOccurrence, round: editing.round + 1 })
      setReloaded(notice)
    }
    return (
      <>
        <DialogHeader>
          <DialogTitle>{t('calendar.form.titleEdit')}</DialogTitle>
          <DialogDescription>{t('calendar.form.descriptionEdit')}</DialogDescription>
        </DialogHeader>
        <EventEdit
          key={editing.round}
          opened={editing.opened}
          occurrence={editing.occurrence}
          viewerZone={zone}
          privateLocked={!organises && !hasPermission(me, 'calendar.manage')}
          attendees={attendees.data}
          reloaded={reloaded}
          stale={changedSince(editing.opened, opened) || timesMoved(editing.occurrence, occurrence)}
          onReload={() => reload(opened, occurrence, false)}
          onConflict={() =>
            // The notice comes with the fresh values: the form is re-keyed with them.
            void Promise.all([
              event.refetch({ cancelRefetch: false }),
              stored?.series_id ? series.refetch({ cancelRefetch: false }) : null,
            ]).then(([fresh, freshSeries]) => {
              const now = currentOf(clicked, fresh.data, found)
              reload(
                {
                  ...opened,
                  event: fresh.data ?? opened.event,
                  series: freshSeries?.data ?? opened.series,
                },
                now === 'gone' ? occurrence : now,
                true,
              )
            })
          }
          onDone={onClose}
          onCancel={() => setEditing(null)}
        />
      </>
    )
  }

  return (
    <>
      <DialogHeader>
        <DialogTitle className={occurrence.redacted || stored?.redacted ? 'italic' : undefined}>
          {title}
        </DialogTitle>
        <DialogDescription>{whenText(t, occurrence, zone, i18n.language)}</DialogDescription>
      </DialogHeader>
      <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
        {(stored?.location ?? occurrence.location) && (
          <>
            <dt className="text-muted-foreground">{t('calendar.event.location')}</dt>
            <dd>{stored?.location ?? occurrence.location}</dd>
          </>
        )}
        <dt className="text-muted-foreground">{t('calendar.event.calendar')}</dt>
        <dd>{calendarLabel(t, calendar)}</dd>
        {full && stored?.organizer_email && (
          <>
            <dt className="text-muted-foreground">{t('calendar.event.organiserAddress')}</dt>
            <dd>{stored.organizer_email}</dd>
          </>
        )}
      </dl>
      {stored && (
        <a href={eventIcsUrl(stored.id)} download className="self-start text-sm underline">
          {t('calendar.transfer.exportEvent')}
        </a>
      )}
      {stored?.description && (
        <div className="text-sm">
          <h3 className="sr-only">{t('calendar.view.description')}</h3>
          <p className="whitespace-pre-wrap">{stored.description}</p>
        </div>
      )}
      <Notes occurrence={occurrence} kind={kind} cancelled={cancelled} />
      {stored?.visibility === 'private' && full && (
        <p className="text-sm text-muted-foreground">{t('calendar.view.private')}</p>
      )}
      {organises && <p className="text-sm text-muted-foreground">{t('calendar.view.organiser')}</p>}
      {(occurrence.redacted || stored?.redacted) && (
        <p className="text-sm text-muted-foreground">{t('calendar.event.redacted')}</p>
      )}
      {refused && <p className="text-sm text-muted-foreground">{t('errors.event.private')}</p>}
      {event.isError && (
        <p role="alert" className="text-sm text-destructive">
          {t('calendar.view.loadFailed')} {errorMessage(t, event.error)}
        </p>
      )}
      {stored && full && (
        <Attendees
          event={stored}
          attendees={attendees}
          canEdit={canEdit}
          series={kind === 'series'}
        />
      )}
      {mine && !cancelled && stored && (
        <div className="flex flex-col gap-2">
          <AnswerButtons
            current={mine.response}
            pending={respond.isPending}
            onAnswer={(response) =>
              respond.mutate({ eventId: stored.id, response, version: stored.version })
            }
          />
          <p role="status" className="text-sm text-muted-foreground">
            {respond.error instanceof ApiError && respond.error.isVersionConflict
              ? t('calendar.answer.conflict')
              : respond.isError
                ? errorMessage(t, respond.error)
                : respond.isSuccess
                  ? t('calendar.answer.saved')
                  : null}
          </p>
        </div>
      )}
      {stored && <Reminders event={stored} />}
      {canEdit && opened && (
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="outline" onClick={() => setDeleting(true)}>
            {t('calendar.view.delete')}
          </Button>
          <Button
            type="button"
            onClick={() => {
              setReloaded(false)
              setEditing({ opened, occurrence, round: 0 })
            }}
          >
            {t('calendar.view.edit')}
          </Button>
        </div>
      )}
      {opened && (
        <ScopeDialog
          open={deleting}
          onOpenChange={(open) => {
            setDeleting(open)
            remove.reset()
          }}
          action="delete"
          choices={choices}
          title={title}
          pending={remove.isPending}
          error={remove.error}
          onConfirm={(choice) => remove.mutate(targetOf(choice, opened), { onSuccess: onClose })}
        />
      )}
    </>
  )
}

/** Whether the event (or an override's series) changed since the form was opened. */
function changedSince(was: Opened, now: Opened): boolean {
  if (was.event.version !== now.event.version) return true
  return Boolean(was.series && now.series && was.series.version !== now.series.version)
}
