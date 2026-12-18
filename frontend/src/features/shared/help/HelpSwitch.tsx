import { useId, type ReactNode } from 'react'
import { FieldHelp } from './FieldHelp'

/** A switch of a settings form: a checkbox, its label and the sentence that says what
 *  it does, linked through `aria-describedby` so a screen reader reads the consequence
 *  with the switch (plan Schlusspaket Task 8). */
export function HelpSwitch({
  checked,
  disabled = false,
  onChange,
  label,
  help,
}: {
  checked: boolean
  disabled?: boolean
  onChange: (on: boolean) => void
  label: ReactNode
  help: ReactNode
}) {
  const id = useId()
  return (
    <div className="flex items-start gap-2 text-sm">
      <input
        id={id}
        type="checkbox"
        className="mt-0.5 size-4 accent-primary"
        checked={checked}
        disabled={disabled}
        aria-describedby={`${id}-help`}
        onChange={(event) => onChange(event.target.checked)}
      />
      <div>
        <label htmlFor={id} className="font-medium">
          {label}
        </label>
        <FieldHelp id={`${id}-help`}>{help}</FieldHelp>
      </div>
    </div>
  )
}
