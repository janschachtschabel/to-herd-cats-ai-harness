import type { ReactNode } from 'react'

export function SectionHeading({ children }: { children: ReactNode }) {
  return (
    <h2 className="px-2 pt-4 pb-1 text-xs font-medium text-sidebar-muted-foreground">{children}</h2>
  )
}
