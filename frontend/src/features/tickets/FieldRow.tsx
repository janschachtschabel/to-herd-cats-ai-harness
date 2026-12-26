import { useId, type ReactNode } from 'react'

/** One field: its label with what changes it, and the control (`editable`) or just the value. */
export function FieldRow({
  label,
  editable = true,
  action,
  children,
}: {
  label: string
  editable?: boolean
  /** Buttons at the end of the label's line. */
  action?: ReactNode
  children: (id: string) => ReactNode
}) {
  const id = useId()
  const className = 'text-xs font-medium text-muted-foreground'
  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-center justify-between gap-2">
        {editable ? (
          <label htmlFor={id} className={className}>
            {label}
          </label>
        ) : (
          <span id={`${id}-label`} className={className}>
            {label}
          </span>
        )}
        {action && <div className="-my-1 flex gap-1">{action}</div>}
      </div>
      {children(id)}
    </div>
  )
}
