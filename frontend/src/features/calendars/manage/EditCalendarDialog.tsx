import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { FormActions, SaveError } from '@/features/shared/forms'
import { bodyResolver } from '@/lib/formResolver'
import { bodySchema } from '@/lib/schemas'
import type { Calendar } from '../queries'
import { CalendarFields } from './CalendarFields'
import {
  changedMeanwhile,
  changesOf,
  nameProblem,
  valuesOf,
  type CalendarField,
  type CalendarValues,
} from './form'
import { useCalendarMutations, useReloadCalendars } from './queries'

const updateSchema = bodySchema('CalendarUpdate')

/** Rename, retone or rezone a calendar (`calendar.moderate`). `calendar` is the list's
 *  current row: the form keeps the version it opened with until a 409 asks for the
 *  current one, keeps what one typed and names the fields someone else changed. */
export function EditCalendarDialog({
  calendar,
  label,
  open,
  onOpenChange,
}: {
  calendar: Calendar
  label: string
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{t('calendar.manage.editTitle', { name: label })}</DialogTitle>
          <DialogDescription>{t('calendar.manage.editDescription')}</DialogDescription>
        </DialogHeader>
        {open && (
          <EditForm
            calendar={calendar}
            placeholder={calendar.name === null ? label : undefined}
            onDone={() => onOpenChange(false)}
          />
        )}
      </DialogContent>
    </Dialog>
  )
}

function EditForm({
  calendar,
  placeholder,
  onDone,
}: {
  calendar: Calendar
  placeholder: string | undefined
  onDone: () => void
}) {
  const { t } = useTranslation()
  const { update } = useCalendarMutations()
  const reloadLists = useReloadCalendars()
  // What one changed is judged against the row as opened; after a 409 it goes at the
  // list's current version, and what one typed stays.
  const [opened] = useState(calendar)
  const [version, setVersion] = useState(calendar.version)
  const [reloading, setReloading] = useState(false)
  if (reloading && calendar.version !== version) {
    setVersion(calendar.version)
    setReloading(false)
  }
  const [resolver] = useState(() =>
    bodyResolver<CalendarValues>(updateSchema, (values) => changesOf(opened, values)),
  )
  const form = useForm<CalendarValues>({ resolver, defaultValues: valuesOf(calendar) })
  const reload = () => {
    update.reset()
    setReloading(true)
    void reloadLists()
  }
  const meanwhile = version !== opened.version ? changedMeanwhile(opened, calendar) : []
  return (
    <form
      noValidate
      className="flex flex-col gap-4"
      onSubmit={form.handleSubmit((values) => {
        const problem = nameProblem(opened, values)
        if (problem) {
          form.setError('name', { message: t(`calendar.manage.${problem}`) }, { shouldFocus: true })
          return
        }
        update.mutate(
          { id: opened.id, body: changesOf(opened, values, version) },
          { onSuccess: onDone },
        )
      })}
    >
      <CalendarFields form={form} namePlaceholder={placeholder} />
      {meanwhile.length > 0 && <ChangedMeanwhile fields={meanwhile} />}
      <SaveError error={update.error} onReload={reload} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={update.isPending || reloading}>
          {t('actions.save')}
        </Button>
      </FormActions>
    </form>
  )
}

const FIELD_LABELS: Record<CalendarField, string> = {
  name: 'calendar.manage.name',
  color: 'calendar.manage.tone',
  time_zone: 'calendar.manage.zone',
}

/** After loading the current version: which fields someone else changed (the form
 *  still shows what one typed, and only one's own changes are sent). */
function ChangedMeanwhile({ fields }: { fields: CalendarField[] }) {
  const { t } = useTranslation()
  return (
    <p role="status" className="rounded-md border bg-muted px-3 py-2 text-sm">
      {t('calendar.manage.changedMeanwhile', {
        fields: fields.map((field) => t(FIELD_LABELS[field])).join(', '),
      })}
    </p>
  )
}
