import { useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { hasPermission, useMe } from '@/features/auth/queries'
import { ApiError } from '@/lib/api'
import { draftOf } from '../attendees/draft'
import type { Attendee } from '../attendees/queries'
import { FormAvailability } from '../availability/FormAvailability'
import { peopleOf } from '../availability/people'
import type { Occurrence } from '../queries'
import {
  changeOf,
  choicesFor,
  kindOf,
  reshapes,
  ruleIsNew,
  targetOf,
  type Choice,
  type Opened,
} from './change'
import { EventForm } from './EventForm'
import { unknownZone, valuesOf, type EventValues } from './form'
import { useChangeEvent } from './queries'
import { ScopeDialog } from './ScopeDialog'
import { StepNote } from './ViewNotes'

/** Changing an event in the dialog (plan M10 task 11): the form at the opened
 *  occurrence; a series asks on saving which occurrences it reaches (`ScopeDialog`).
 *  Moving is changing the times; there is no dragging. The form keeps the event as
 *  it was opened: when it changed meanwhile (`stale`) a notice offers to reload it
 *  (`onReload`, dropping what one typed). A 409 (someone changed it meanwhile), on
 *  saving or from the dry run, reloads the event and says so (`onConflict`; the
 *  caller re-keys this form with the fresh event and passes `reloaded`). Reloading
 *  waits for the window to be read at the fresh row (`waiting`, `failed`;
 *  RC-M10a-5). */
export function EventEdit({
  opened,
  occurrence,
  viewerZone,
  privateLocked,
  attendees,
  reloaded,
  stale,
  waiting = false,
  failed = false,
  onReload,
  onConflict,
  onDone,
  onCancel,
}: {
  opened: Opened
  occurrence: Occurrence
  viewerZone: string
  privateLocked: boolean
  /** Whose availability shows beside the times (the event's own attendees). */
  attendees?: Attendee[] | undefined
  reloaded: boolean
  stale: boolean
  waiting?: boolean
  failed?: boolean
  onReload: () => void
  onConflict: () => void
  onDone: () => void
  onCancel: () => void
}) {
  const { t } = useTranslation()
  const change = useChangeEvent()
  const kind = kindOf(opened.event)
  const initial = useMemo(
    () =>
      valuesOf(
        opened.event,
        { start: occurrence.start, end: occurrence.end },
        opened.series ?? opened.event,
        viewerZone,
      ),
    [opened.event, opened.series, occurrence.start, occurrence.end, viewerZone],
  )
  const unread = unknownZone(opened.event, opened.series ?? opened.event)
  // The form changes the occurrence opened (the scope is chosen on saving): of a
  // series that is no override, only that occurrence is left out (RC12a-1).
  const leftOut = {
    event: opened.event.id,
    occurrence: kind === 'series' ? opened.occurrence : null,
  }
  const [asked, setAsked] = useState<EventValues | null>(null)
  const me = useMe()
  const meId = me?.user.id
  const { people, addresses } = useMemo(() => {
    const drafts = (attendees ?? []).map(draftOf)
    const lead = opened.event.organizer
    const name =
      lead?.type === 'user' && lead.id === meId
        ? t('calendar.availability.you')
        : (drafts.find((d) => d.id === lead?.id)?.name ?? t('calendar.availability.organiser'))
    const kind = lead?.type === 'user' || lead?.type === 'agent' ? lead.type : null
    return peopleOf(drafts, lead && kind ? { id: lead.id, name, kind } : null)
  }, [attendees, opened.event.organizer, meId, t])
  const choices = kind === 'override' && !opened.series ? (['this'] as Choice[]) : choicesFor(kind)

  const conflicted = () => {
    setAsked(null)
    onConflict()
  }
  const save = (choice: Choice, values: EventValues) => {
    const target = targetOf(choice, opened)
    const body = changeOf(initial, values, target)
    if (!body) return onDone()
    change.mutate(
      { target, body },
      {
        onSuccess: onDone,
        onError: (error) => {
          if (error instanceof ApiError && error.isVersionConflict) conflicted()
        },
      },
    )
  }
  const conflict = change.error instanceof ApiError && change.error.isVersionConflict

  return (
    <>
      <EventForm
        initial={initial}
        privateLocked={privateLocked}
        ruleLocked={kind === 'override' && !opened.series}
        follow={kind === 'single'}
        submitLabel={t('calendar.form.submitEdit')}
        pending={change.isPending}
        error={asked || conflict ? null : change.error}
        notice={
          <>
            {unread && (
              <Alert>
                <AlertDescription className="text-foreground">
                  {t('calendar.form.zoneUnknown', { zone: unread, shown: viewerZone })}
                </AlertDescription>
              </Alert>
            )}
            {stale ? (
              <Alert>
                <AlertDescription className="flex flex-col items-start gap-2 text-foreground">
                  {t('calendar.form.changedMeanwhile')}
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    disabled={waiting}
                    onClick={onReload}
                  >
                    {t('calendar.form.reload')}
                  </Button>
                </AlertDescription>
              </Alert>
            ) : reloaded ? (
              <Alert>
                <AlertDescription className="text-foreground">
                  {t('calendar.form.reloaded')}
                </AlertDescription>
              </Alert>
            ) : null}
            <StepNote waiting={waiting} failed={failed} />
          </>
        }
        onSubmit={(values) => {
          change.reset()
          if (choices.length === 1) save(choices[0]!, values)
          else setAsked(values)
        }}
        onCancel={onCancel}
      >
        {(form) =>
          hasPermission(me, 'directory.read') && (
            <FormAvailability
              form={form}
              people={people}
              addresses={addresses}
              exceptEvent={leftOut}
              follow={kind === 'single'}
            />
          )
        }
      </EventForm>
      <ScopeDialog
        open={asked !== null}
        onOpenChange={(open) => !open && setAsked(null)}
        action="save"
        choices={choices}
        blocked={
          asked && ruleIsNew(initial, asked) ? { this: t('calendar.scope.ruleNotThis') } : {}
        }
        preview={(choice) => {
          // „Folgende“ and „alle“ with a new rule or new times may drop overrides and
          // deleted occurrences: the dry run counts them (R11-5).
          if (!asked || choice === 'this' || !reshapes(initial, asked)) return null
          const target = targetOf(choice, opened)
          const body = changeOf(initial, asked, target)
          return body ? { target, body } : null
        }}
        onPreviewConflict={conflicted}
        reopens={{
          private: Boolean(asked && initial.private && !asked.private),
          cancelled: Boolean(
            asked && initial.status === 'cancelled' && asked.status !== 'cancelled',
          ),
        }}
        pending={change.isPending}
        error={change.error}
        onConfirm={(choice) => asked && save(choice, asked)}
      />
    </>
  )
}
