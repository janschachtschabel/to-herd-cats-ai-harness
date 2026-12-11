import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { hasPermission, useMe } from '@/features/auth/queries'
import { FormActions } from '@/features/shared/forms'
import { errorMessage } from '@/lib/errors'
import { AttendeeEditor } from '../attendees/AttendeeEditor'
import { attendeeIn, type Draft } from '../attendees/draft'
import { FormAvailability } from '../availability/FormAvailability'
import { peopleOf } from '../availability/people'
import type { Day } from '../dates'
import { EventForm } from './EventForm'
import { createBody, newValues } from './form'
import { useCreateEvent } from './queries'

export interface WritableCalendar {
  id: string
  label: string
}

/** „Neuer Termin“ (plan M10 task 11): in one of the calendars one may write to (from
 *  their spaces' `my_role`), on `day` in the viewer's zone, with its attendees. */
export function EventDialog({
  open,
  onOpenChange,
  calendars,
  day,
  zone,
  onCloseAutoFocus,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  calendars: WritableCalendar[]
  day: Day
  zone: string
  /** Where the focus goes on closing (the dialog has no trigger to return to). */
  onCloseAutoFocus?: (event: Event) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent
        className="max-h-[90vh] overflow-y-auto sm:max-w-lg"
        onCloseAutoFocus={onCloseAutoFocus}
      >
        <DialogHeader>
          <DialogTitle>{t('calendar.form.titleCreate')}</DialogTitle>
          <DialogDescription>{t('calendar.form.descriptionCreate')}</DialogDescription>
        </DialogHeader>
        {open && calendars.length > 0 && (
          <CreateForm
            calendars={calendars}
            day={day}
            zone={zone}
            onDone={() => onOpenChange(false)}
          />
        )}
      </DialogContent>
    </Dialog>
  )
}

function CreateForm({
  calendars,
  day,
  zone,
  onDone,
}: {
  calendars: WritableCalendar[]
  day: Day
  zone: string
  onDone: () => void
}) {
  const { t } = useTranslation()
  const me = useMe()
  const create = useCreateEvent()
  const [attendees, setAttendees] = useState<Draft[]>([])
  const [typing, setTyping] = useState(false)
  const [unsent, setUnsent] = useState(false)
  const [initial] = useState(() => newValues({ calendarId: calendars[0]!.id, day, zone }))
  const canAsk = hasPermission(me, 'directory.read')
  const { people, addresses } = peopleOf(
    attendees,
    me ? { id: me.user.id, name: t('calendar.availability.you'), kind: 'user' } : null,
  )
  const invited = create.data?.invited
  if (invited)
    return (
      <div className="flex flex-col gap-4">
        <Alert variant="destructive">
          <AlertDescription>
            <p className="font-medium text-destructive">{t('calendar.form.invitesFailed')}</p>
            <p>{errorMessage(t, invited)}</p>
          </AlertDescription>
        </Alert>
        <FormActions>
          <Button type="button" onClick={onDone}>
            {t('calendar.form.done')}
          </Button>
        </FormActions>
      </div>
    )
  return (
    <EventForm
      initial={initial}
      calendars={calendars}
      submitLabel={t('calendar.form.submitCreate')}
      pending={create.isPending}
      error={create.error}
      onSubmit={(values) => {
        if (typing) return setUnsent(true)
        create.mutate(
          {
            calendarId: values.calendarId,
            body: createBody(values),
            attendees: attendees.map(attendeeIn),
          },
          { onSuccess: (made) => !made.invited && onDone() },
        )
      }}
      onCancel={onDone}
    >
      {(form) => (
        <>
          <section className="flex flex-col gap-2" aria-label={t('calendar.attendees.title')}>
            <h3 className="text-sm font-medium">{t('calendar.attendees.title')}</h3>
            <AttendeeEditor
              value={attendees}
              onChange={setAttendees}
              canSearch={canAsk}
              onTyping={(now) => {
                setTyping(now)
                if (!now) setUnsent(false)
              }}
            />
            {unsent && typing && (
              <p role="alert" className="text-sm text-destructive">
                {t('calendar.attendees.unsent')}
              </p>
            )}
          </section>
          {canAsk && <FormAvailability form={form} people={people} addresses={addresses} follow />}
        </>
      )}
    </EventForm>
  )
}
