import { useId, useMemo, type ReactNode } from 'react'
import type { UseFormReturn } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { Textarea } from '@/components/ui/textarea'
import { timeZones } from '@/features/automations/zoned'
import { Field } from '@/features/shared/forms'
import { RecurrenceField } from '../recurrence/RecurrenceField'
import type { Recurrence } from '../recurrence/rrule'
import { anchorOf, moveStart, toggleAllDay, type EventValues } from './form'

const STATUSES = ['confirmed', 'tentative', 'cancelled'] as const

/** The event dialog's fields. Moving the start moves the end with it, all-day
 *  switches the busy default (`form.ts`); everything else is plain. */
export function EventFields({
  form,
  calendars,
  original,
  privateLocked,
  follow,
  ruleLocked,
}: {
  form: UseFormReturn<EventValues>
  /** Where a new event may go (creating only). */
  calendars?: { id: string; label: string }[] | undefined
  /** The rule as loaded (a custom one can be chosen again). */
  original: Recurrence | null
  /** Only its organiser (or `calendar.manage`) changes an event's visibility. */
  privateLocked: boolean
  /** A weekly rule on the start's weekday follows the start (making an event or
   *  changing a single one; a series' occurrence may move alone). */
  follow: boolean
  /** No series editor (an override whose series one cannot read). */
  ruleLocked: boolean
}) {
  const { t } = useTranslation()
  const values = form.watch()
  const errors = form.formState.errors
  const zones = useMemo(() => timeZones(), [])
  const apply = (next: EventValues) => {
    for (const key of Object.keys(next) as (keyof EventValues)[]) {
      if (next[key] !== values[key]) form.setValue(key, next[key], { shouldDirty: true })
    }
  }

  return (
    <div className="flex flex-col gap-4">
      {calendars && (
        <Field label={t('calendar.form.calendar')} error={errors.calendarId?.message}>
          {(props) => (
            <NativeSelect {...props} {...form.register('calendarId')}>
              {calendars.map((calendar) => (
                <option key={calendar.id} value={calendar.id}>
                  {calendar.label}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
      )}
      <Field label={t('calendar.form.title')} error={errors.title?.message}>
        {(props) => <Input {...props} autoFocus {...form.register('title')} />}
      </Field>
      <Check
        label={t('calendar.form.allDay')}
        checked={values.allDay}
        onChange={(checked) => apply(toggleAllDay(values, checked))}
      />
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label={t('calendar.form.startDate')} error={errors.startDate?.message}>
          {(props) => (
            <Input
              {...props}
              type="date"
              value={values.startDate}
              onChange={(e) => apply(moveStart(values, { startDate: e.target.value }, { follow }))}
            />
          )}
        </Field>
        {!values.allDay && (
          <Field label={t('calendar.form.startTime')}>
            {(props) => (
              <Input
                {...props}
                type="time"
                value={values.startTime}
                onChange={(e) =>
                  apply(moveStart(values, { startTime: e.target.value }, { follow }))
                }
              />
            )}
          </Field>
        )}
        <Field label={t('calendar.form.endDate')} error={errors.endDate?.message}>
          {(props) => <Input {...props} type="date" {...form.register('endDate')} />}
        </Field>
        {!values.allDay && (
          <Field label={t('calendar.form.endTime')}>
            {(props) => <Input {...props} type="time" {...form.register('endTime')} />}
          </Field>
        )}
      </div>
      {!values.allDay && (
        <Field label={t('calendar.form.zone')} error={errors.zone?.message}>
          {(props) => (
            <NativeSelect {...props} {...form.register('zone')}>
              {!zones.includes(values.zone) && <option value={values.zone}>{values.zone}</option>}
              {zones.map((zone) => (
                <option key={zone} value={zone}>
                  {zone}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
      )}
      {!ruleLocked && (
        <RecurrenceField
          value={values.recurrence}
          original={original}
          anchor={anchorOf(values)}
          error={errors.recurrence?.message}
          onChange={(next) => form.setValue('recurrence', next, { shouldDirty: true })}
        />
      )}
      <Field label={t('calendar.form.location')} error={errors.location?.message}>
        {(props) => <Input {...props} {...form.register('location')} />}
      </Field>
      <Field
        label={t('calendar.form.description')}
        hint={t('calendar.form.descriptionHint')}
        error={errors.description?.message}
      >
        {(props) => <Textarea {...props} rows={3} {...form.register('description')} />}
      </Field>
      <Field label={t('calendar.form.status')}>
        {(props) => (
          <NativeSelect {...props} {...form.register('status')}>
            {STATUSES.map((status) => (
              <option key={status} value={status}>
                {t(`calendar.form.statuses.${status}`)}
              </option>
            ))}
          </NativeSelect>
        )}
      </Field>
      <Check
        label={t('calendar.form.busy')}
        hint={t('calendar.form.busyHint')}
        checked={values.busy}
        onChange={(checked) => form.setValue('busy', checked, { shouldDirty: true })}
      />
      <Check
        label={t('calendar.form.private')}
        hint={
          privateLocked ? t('calendar.form.privateOrganiserOnly') : t('calendar.form.privateHint')
        }
        checked={values.private}
        disabled={privateLocked}
        onChange={(checked) => form.setValue('private', checked, { shouldDirty: true })}
      />
    </div>
  )
}

function Check({
  label,
  hint,
  checked,
  disabled,
  onChange,
}: {
  label: string
  hint?: ReactNode
  checked: boolean
  disabled?: boolean
  onChange: (checked: boolean) => void
}) {
  const id = useId()
  return (
    <div className="flex flex-col gap-0.5">
      <label className="flex items-center gap-2 text-sm font-medium has-disabled:opacity-60">
        <input
          type="checkbox"
          className="size-4 accent-primary"
          checked={checked}
          disabled={disabled}
          aria-describedby={hint ? `${id}-hint` : undefined}
          onChange={(event) => onChange(event.target.checked)}
        />
        {label}
      </label>
      {hint && (
        <p id={`${id}-hint`} className="ml-6 text-xs text-muted-foreground">
          {hint}
        </p>
      )}
    </div>
  )
}
