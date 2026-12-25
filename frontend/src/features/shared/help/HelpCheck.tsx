import { useId, type ComponentProps, type ReactNode } from 'react'

/** A checkbox of a form with its label and the sentence that says what it does, linked
 *  through `aria-describedby` (plan Schlusspaket Task 8). The rest of the props go to
 *  the input, so a form's `register(...)` spreads in; `HelpSwitch` is the controlled one. */
export function HelpCheck({
  label,
  help,
  ...input
}: Omit<ComponentProps<'input'>, 'type'> & { label: ReactNode; help: ReactNode }) {
  const id = useId()
  return (
    <div className="flex items-start gap-2 text-sm">
      <input
        id={id}
        type="checkbox"
        className="mt-0.5 size-4 accent-primary"
        aria-describedby={`${id}-help`}
        {...input}
      />
      <div>
        <label htmlFor={id}>{label}</label>
        <p id={`${id}-help`} className="max-w-4xl text-xs text-muted-foreground">
          {help}
        </p>
      </div>
    </div>
  )
}
