import { FileText, SquareKanban } from 'lucide-react'
import { useSpaceName } from '@/features/spaces/useSpaceName'
import { ticketKey } from '@/features/tickets/refs'
import type { QuickTarget } from './queries'

/** One page or ticket in a list: what it is called and where it lies. */
export function TargetRow({ target }: { target: QuickTarget }) {
  const nameOf = useSpaceName()
  const Icon = target.number === null ? FileText : SquareKanban
  return (
    <span className="flex min-w-0 flex-1 items-baseline gap-2">
      <Icon className="size-3.5 shrink-0 self-center text-muted-foreground" aria-hidden />
      {target.number !== null && (
        <span className="shrink-0 font-mono text-xs text-muted-foreground">
          {ticketKey(target.number)}
        </span>
      )}
      <span className="min-w-0 flex-1 truncate">{target.title}</span>
      <span className="max-w-32 shrink-0 truncate text-xs text-muted-foreground">
        {nameOf({ id: target.space_id, name: target.space_name })}
      </span>
    </span>
  )
}
