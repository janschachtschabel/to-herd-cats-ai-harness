import type { ReactNode } from 'react'
import { cn } from '@/lib/utils'

const TONES = {
  /** An ordinary count: unread, waiting, open. */
  plain: 'bg-sidebar-primary text-sidebar-primary-foreground',
  /** Something addressed to me alone (a mention): the one count that stands out. */
  attention: 'bg-destructive text-white',
} as const

/** A count beside a navigation entry, in one size and two tones across the sidebar
 *  (unslop review 2026-12-18: one count style, red only where it means "you"). The
 *  visible number is `aria-hidden`; `label` says it for screen readers. */
export function CountBadge({
  children,
  label,
  tone = 'plain',
  className,
}: {
  children: ReactNode
  label: string
  tone?: keyof typeof TONES
  className?: string
}) {
  return (
    <span
      className={cn(
        'inline-flex h-5 min-w-5 shrink-0 items-center justify-center rounded-full px-1.5 text-xs font-medium tabular-nums',
        TONES[tone],
        className,
      )}
    >
      <span aria-hidden>{children}</span>
      <span className="sr-only">{label}</span>
    </span>
  )
}
