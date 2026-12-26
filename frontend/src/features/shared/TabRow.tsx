import type { ReactNode } from 'react'
import { cn } from '@/lib/utils'

/** Whether a tab is what is shown: the page itself, the group that holds it, or not. */
export type TabState = 'page' | 'group' | 'none'

export interface TabLook {
  activeOptions: { exact: true }
  'aria-current': 'page' | 'true' | undefined
  className: string
}

const BASE =
  'inline-flex items-center gap-1.5 text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none'

/** The look of one tab as a link. The router marks a link current by itself; here the
 *  caller decides, so only exact addresses count for the router. */
export function tabLook(state: TabState, nested = false): TabLook {
  const on = state !== 'none'
  return {
    activeOptions: { exact: true },
    'aria-current': state === 'page' ? 'page' : state === 'group' ? 'true' : undefined,
    className: cn(
      BASE,
      nested ? 'rounded-md px-3 py-1.5' : '-mb-px border-b-2 px-3 py-2',
      on ? 'font-medium text-foreground' : 'text-muted-foreground hover:text-foreground',
      nested ? on && 'bg-muted' : on ? 'border-primary' : 'border-transparent hover:border-border',
    ),
  }
}

/** A row of tabs (links); `nested`, the pages of the tab above it. It wraps: no tab is
 *  ever cut off or hidden beside the screen. */
export function TabRow({
  label,
  nested = false,
  children,
}: {
  label: string
  nested?: boolean
  children: ReactNode
}) {
  return (
    <nav
      aria-label={label}
      className={cn('flex flex-wrap gap-1 print:hidden', !nested && 'border-b')}
    >
      {children}
    </nav>
  )
}
