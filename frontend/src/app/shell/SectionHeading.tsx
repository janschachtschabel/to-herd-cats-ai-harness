import type { ReactNode } from 'react'

export function SectionHeading({
  as: Heading = 'h2',
  children,
}: {
  as?: 'h2' | 'h3'
  children: ReactNode
}) {
  return (
    <Heading className="px-2 pt-4 pb-1 text-xs font-medium text-sidebar-muted-foreground">
      {children}
    </Heading>
  )
}
