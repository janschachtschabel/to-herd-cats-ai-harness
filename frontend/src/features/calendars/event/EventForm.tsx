import { useMemo, type ReactNode } from 'react'
import { useForm, type FieldErrors, type Resolver, type UseFormReturn } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { FormActions, SaveError } from '@/features/shared/forms'
import { bodyResolver } from '@/lib/formResolver'
import { bodySchema } from '@/lib/schemas'
import { EventFields } from './EventFields'
import { createBody, problemsOf, type EventValues } from './form'

const createSchema = bodySchema('EventCreate')

/** Where an issue of the body belongs in the form. */
const FIELD_OF: Record<string, keyof EventValues> = {
  starts_at: 'startDate',
  ends_at: 'endDate',
  first_day: 'startDate',
  last_day: 'endDate',
  time_zone: 'zone',
  rrule: 'recurrence',
}

/** Checks the values as the body they make (the schema from openapi.json) and by the
 *  form's own rules (`problemsOf`), each message at its field. */
function useEventResolver(): Resolver<EventValues> {
  const { t } = useTranslation()
  return useMemo(() => {
    const body = bodyResolver<EventValues>(createSchema, createBody, (path) => {
      const head = path.split('.')[0] ?? path
      return FIELD_OF[head] ?? head
    })
    return async (values, context, options) => {
      const result = await body(values, context, options)
      const errors: Record<string, { type: string; message: string }> = {
        ...(result.errors as Record<string, { type: string; message: string }>),
      }
      for (const [field, problem] of Object.entries(problemsOf(values))) {
        errors[field] ??= { type: 'problem', message: t(`calendar.form.problems.${problem}`) }
      }
      if (Object.keys(errors).length === 0) return { values, errors: {} }
      return { values: {}, errors: errors as FieldErrors<EventValues> }
    }
  }, [t])
}

/** The event dialog's form, for making and for changing an event: the fields, what
 *  the caller adds below them (attendees when making one), the save error and the
 *  buttons. `onSubmit` gets the checked values. */
export function EventForm({
  initial,
  calendars,
  privateLocked = false,
  ruleLocked = false,
  follow = Boolean(calendars),
  submitLabel,
  pending,
  error,
  notice,
  children,
  onSubmit,
  onCancel,
}: {
  initial: EventValues
  calendars?: { id: string; label: string }[]
  privateLocked?: boolean
  ruleLocked?: boolean
  /** A weekly rule follows the start (making an event, or changing a single one). */
  follow?: boolean
  submitLabel: string
  pending: boolean
  error: unknown
  notice?: ReactNode
  /** Below the fields; a function gets the form (the availability reads and sets its
   *  times). */
  children?: ReactNode | ((form: UseFormReturn<EventValues>) => ReactNode)
  onSubmit: (values: EventValues) => void
  onCancel: () => void
}) {
  const { t } = useTranslation()
  const resolver = useEventResolver()
  const form = useForm<EventValues>({ defaultValues: initial, resolver })
  const original = initial.recurrence
  return (
    <form
      noValidate
      className="flex flex-col gap-4"
      onSubmit={form.handleSubmit((values) => onSubmit(values))}
    >
      {notice}
      <EventFields
        form={form}
        calendars={calendars}
        original={original}
        privateLocked={privateLocked}
        follow={follow}
        ruleLocked={ruleLocked}
      />
      {typeof children === 'function' ? children(form) : children}
      <SaveError error={error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onCancel}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={pending}>
          {submitLabel}
        </Button>
      </FormActions>
    </form>
  )
}
