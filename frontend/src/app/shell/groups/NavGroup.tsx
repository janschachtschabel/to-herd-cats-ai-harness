import { useRouterState } from '@tanstack/react-router'
import { ChevronRight } from 'lucide-react'
import { useEffect, useId, useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { cn } from '@/lib/utils'
import { navLinkClass } from '../navStyles'
import { closedKeys, shortKeys, type GroupId } from './memory'
import { useMemoryOf } from './useMemory'

export interface NavItem {
  key: string
  /** The address of its page; pages below it are its too. */
  path: string
  waiting?: boolean
  /** Shows before the others while the group is short, wherever it stands. */
  early?: boolean
  link: ReactNode
}

/** Entries under a heading of their own within a group (none: directly in the group). */
export interface NavPart {
  key: string
  label?: string
  items: readonly NavItem[]
}

/** A group of the sidebar whose heading folds it. Closed, it still shows where one is
 *  and what waits; open and long, it shows a few entries and offers the rest. */
export function NavGroup({
  id,
  label,
  action,
  parts,
  note,
  failure,
  after,
  waitsBeyond = false,
  foot,
}: {
  id: GroupId
  label: string
  /** Beside the heading: making a new one. */
  action?: ReactNode
  parts: readonly NavPart[]
  /** Said in place of entries while the group is open: loading, none yet. */
  note?: ReactNode
  /** The list could not be read: said while the group is closed too. */
  failure?: ReactNode
  /** Below the entries once all that are loaded show. */
  after?: ReactNode
  /** Something waits in an entry that is not loaded yet: `after` shows in any case. */
  waitsBeyond?: boolean
  /** Below everything, while the group is open or its page is the one shown. */
  foot?: { path: string; link: ReactNode }
}) {
  const { t } = useTranslation()
  const memory = useMemoryOf()
  const listId = useId()
  const [all, setAll] = useState(false)
  const pathname = useRouterState({ select: (state) => state.location.pathname })
  const items = parts
    .flatMap((part) => part.items)
    .map((item) => ({
      key: item.key,
      waiting: item.waiting === true,
      early: item.early === true,
      current: pathname === item.path || pathname.startsWith(`${item.path}/`),
    }))
  const current = items.find((item) => item.current)?.key
  const atFoot = foot !== undefined && pathname === foot.path
  const { use, reveal } = memory
  useEffect(() => {
    if (current) use(id, current)
    // An overview is where the app starts: opening it is no sign of what she uses.
    else if (atFoot) reveal(id)
  }, [id, current, use, atFoot, reveal])

  const open = memory.isOpen(id)
  const short = shortKeys(items, memory.recent(id))
  const long = items.length > short.size
  const shown = !open ? closedKeys(items) : all ? null : short
  return (
    <>
      <div className="mt-3 flex items-center justify-between pr-1">
        <h2 className="min-w-0 flex-1">
          <button
            type="button"
            aria-expanded={open}
            aria-controls={listId}
            onClick={() => memory.choose(id, !open)}
            className="flex w-full items-center gap-1 rounded-md px-1 py-1 text-xs font-medium text-sidebar-muted-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground"
          >
            <ChevronRight className={cn('size-3.5 shrink-0', open && 'rotate-90')} aria-hidden />
            <span className="truncate">{label}</span>
          </button>
        </h2>
        {action}
      </div>
      <div id={listId}>
        {failure}
        {open && note}
        {parts.map((part) => {
          const entries = part.items.filter((item) => !shown || shown.has(item.key))
          if (entries.length === 0) return null
          return (
            <div key={part.key}>
              {part.label && (
                <h3 className="truncate px-2 pt-2 pb-0.5 text-xs text-sidebar-muted-foreground">
                  {part.label}
                </h3>
              )}
              <ul className="flex flex-col gap-0.5">
                {entries.map((item) => (
                  <li key={item.key}>{item.link}</li>
                ))}
              </ul>
            </div>
          )
        })}
        {open && long && (
          <button
            type="button"
            aria-expanded={all}
            aria-controls={listId}
            className={cn(navLinkClass, 'w-full text-sidebar-muted-foreground')}
            onClick={() => setAll(!all)}
          >
            {t(all ? 'nav.showLess' : 'nav.showMore')}
            <span className="sr-only">: {label}</span>
          </button>
        )}
        {((open && (all || !long)) || waitsBeyond) && after}
        {(open || atFoot) && foot?.link}
      </div>
    </>
  )
}
