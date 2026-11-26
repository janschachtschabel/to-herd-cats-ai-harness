import { useWatch, type UseFormReturn } from 'react-hook-form'
import type { EventValues } from '../event/form'
import { Availability } from './Availability'
import type { Person } from './PersonRow'
import type { LeftOut } from './queries'
import { pickInterval } from './timeline'

/** The availability beside the event's form: it reads the form's times as they are
 *  typed, and a slot found („Zeit finden“) becomes the form's times (with `follow`, a
 *  weekly rule on the start's weekday moves along, as when moving the start). */
export function FormAvailability({
  form,
  people,
  addresses,
  exceptEvent,
  follow,
}: {
  form: UseFormReturn<EventValues>
  people: Person[]
  addresses: string[]
  /** The event being changed (left out of everyone's busy times). */
  exceptEvent?: LeftOut | undefined
  follow: boolean
}) {
  // The form's default values are whole, so what is watched is too.
  const values = useWatch({ control: form.control }) as EventValues
  return (
    <Availability
      people={people}
      addresses={addresses}
      values={values}
      exceptEvent={exceptEvent}
      onPick={(slot) => {
        const before = form.getValues()
        // After a refused save, the picked times are checked at once (no stale error).
        const shouldValidate = form.formState.isSubmitted
        const next = pickInterval(before, slot, { follow })
        for (const key of Object.keys(next) as (keyof EventValues)[]) {
          if (next[key] !== before[key])
            form.setValue(key, next[key], { shouldDirty: true, shouldValidate })
        }
      }}
    />
  )
}
