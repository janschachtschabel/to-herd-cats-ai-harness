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
import { heldOf } from './heldState'
import { HeldBusy } from './Held'
import { changedSince, currentOf, movedTo, timesMoved, type InWindow } from './live'
import { Reminders } from '../reminders/Reminders'
import { useDeleteEvent, useEvent } from './queries'
import { ScopeDialog } from './ScopeDialog'
import { inStep, useStepGate, type WindowRead } from './step'
import { Gone, Notes, StepNote } from './ViewNotes'

/** An opened occurrence (plan M10 task 11): what one sees of it, its attendees and
 *  one's answer; with `calendar.write` in its space (from `my_role`) and full sight
 *  also changing and deleting. A redacted event, or one whose attendees answer 403
 *  `event.private`, offers no editing; one held by its linked calendar (`held`, M10b-C-1)
 *  offers only „busy“ beside her answer and reminders. Its times follow the event as it is refreshed
 *  (`found`: what the window holds of it now; M10a-C-1); one that became an override
 *  shows the override's row (RC-M10a-6). A series occurrence is edited only once the
 *  window was read at its row's version (`window`, RC-M10a-5). */
export function EventView({
  occurrence,
  found = null,
  whole = false,
  window,
  calendar,
  zone,
  onClose,
  onCloseAutoFocus,
}: {
  occurrence: Occurrence | null
  found?: InWindow
  /** A series opened as itself, without one occurrence (a link, RC-M10a-7). */
  whole?: boolean
  window: WindowRead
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
            whole={whole}
            window={window}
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
  whole,
  window,
  calendar,
  zone,
  onClose,
}: {
  occurrence: Occurrence
  found: InWindow
  whole: boolean
  window: WindowRead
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
  const event = useEvent(movedTo(clicked, found) ?? clicked.event_id, { keep: true })
  const stored = event.data
  const deleted = event.error instanceof ApiError && event.error.code === 'event.not_found'
  const current = deleted ? 'gone' : whole ? clicked : currentOf(clicked, stored, found)
  const occurrence = current === 'gone' ? clicked : current
  const series = useEvent(stored?.series_id ?? null)
  const attendees = useAttendees(stored?.id ?? null, {
    enabled: Boolean(stored && !stored.redacted),
  })
  const respond = useRespond()
  const remove = useDeleteEvent()

  const refused = attendees.error instanceof ApiError && attendees.error.code === 'event.private'
  const full = Boolean(stored && !stored.redacted && !refused)
  // Held (M10b-C-1): only busy, her answer and her reminders change here.
  const held = stored && full ? heldOf(stored) : null
  const canEdit = full && !held && Boolean(calendar?.abilities?.write)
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
      ? eventTitle(t, { ...occurrence, title: stored.title, redacted: false }, calendar)
      : eventTitle(t, occurrence, calendar)

  // Editing starts from, or reloads to, the row and the occurrence as they are now,
  // once the window was read at the row's version (RC-M10a-5).
  const gate = useStepGate({
    stepped: inStep(stored, window),
    window,
    ready: opened !== null,
    onReady: (why) => {
      if (!opened) return
      setEditing({ opened, occurrence, round: editing && why !== 'edit' ? editing.round + 1 : 0 })
      setReloaded(why === 'conflict')
    },
  })

  if (current === 'gone') return <Gone title={title} onClose={onClose} />

  if (editing && opened) {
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
          waiting={gate.waiting}
          failed={gate.failed}
          onReload={() => gate.ask('reload')}
          onConflict={() =>
            // The notice comes with the fresh values: the form is re-keyed with them,
            // once the window was read at the fresh row (`ask`).
            void Promise.all([
              event.refetch({ cancelRefetch: false }),
              stored?.series_id ? series.refetch({ cancelRefetch: false }) : null,
            ]).then(() => gate.ask('conflict'))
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
        <DialogDescription>
          {whole ? t('calendar.view.wholeSeries') : whenText(t, occurrence, zone, i18n.language)}
        </DialogDescription>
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
        {stored?.by_agent && (
          <>
            <dt className="text-muted-foreground">{t('calendar.event.aiMark')}</dt>
            <dd>{t('calendar.event.byAgent')}</dd>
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
      {organises && held !== 'event.organised_elsewhere' && (
        <p className="text-sm text-muted-foreground">{t('calendar.view.organiser')}</p>
      )}
      {stored && held && Boolean(calendar?.abilities?.write) && (
        <HeldBusy event={stored} held={held} series={kind === 'series'} />
      )}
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
      {canEdit && opened && !whole && (
        <>
          <StepNote waiting={gate.waiting} failed={gate.failed} />
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setDeleting(true)}>
              {t('calendar.view.delete')}
            </Button>
            <Button type="button" disabled={gate.waiting} onClick={() => gate.ask('edit')}>
              {t('calendar.view.edit')}
            </Button>
          </div>
        </>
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
