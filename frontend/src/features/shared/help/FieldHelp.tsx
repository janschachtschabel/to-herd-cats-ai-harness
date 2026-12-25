import type { ReactNode } from 'react'

/** A help text under a control: the control names it with `aria-describedby={id}`, so
 *  a screen reader reads it with the control (plan Schlusspaket Task 8). The muted
 *  colour keeps WCAG 2.2 AA contrast in both themes (`--muted-foreground`). */
export function FieldHelp({ id, children }: { id: string; children: ReactNode }) {
  return (
    <p id={id} className="max-w-4xl text-xs text-muted-foreground">
      {children}
    </p>
  )
}
