import { useId, type ComponentProps, type ReactNode } from 'react'
import { cn } from '@/lib/utils'

/** One choice of a radio group with the sentence that explains it, linked through
 *  `aria-describedby` so a screen reader reads the consequence with the choice (plan
 *  Schlusspaket Task 8). The rest of the props go to the input (also a form's `register`). */
export function HelpRadio({
  label,
  help,
  className,
  ...input
}: Omit<ComponentProps<'input'>, 'type'> & { label: ReactNode; help: ReactNode }) {
  const id = useId()
  return (
    <label className={cn('flex items-start gap-2 text-sm', className)}>
      <input
        type="radio"
        className="mt-1 accent-primary"
        aria-describedby={`${id}-help`}
        {...input}
      />
      <span>
        <span className="font-medium">{label}</span>
        <span id={`${id}-help`} className="block max-w-4xl text-xs text-muted-foreground">
          {help}
        </span>
      </span>
    </label>
  )
}
