import { useDraggable, useDroppable } from '@dnd-kit/core'
import { Link } from '@tanstack/react-router'
import { Bot, ChevronRight, ClipboardCheck, FilePen, LayoutTemplate, Plus } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { useDropMark } from './move/dropMark'
import { isMemory, type TreeItem } from './tree'

interface ItemProps {
  node: TreeItem
  spaceId: string
  activePath: string | null
  collapsed: ReadonlySet<string>
  toggle: (id: string, open?: boolean) => void
  onCreate?: (parentId: string) => void
  depth: number
  /** The one page in the tab order. */
  stop: string | undefined
  /** Whether pages may be dragged. */
  movable: boolean
}

/** One page of the tree and the pages below it. */
export function PageTreeItem({ node, ...shared }: ItemProps) {
  const { spaceId, activePath, collapsed, toggle, onCreate, depth, stop, movable } = shared
  const { t } = useTranslation()
  const hasChildren = node.children.length > 0
  const expanded = hasChildren && !collapsed.has(node.id)
  const active = node.path === activePath
  const off = !movable || isMemory(node)
  const { setNodeRef, listeners, isDragging } = useDraggable({ id: node.id, disabled: off })
  const row = useDroppable({ id: node.id, disabled: off })
  const mark = useDropMark(node.id)
  const labelId = `page-tree-${node.id}`
  return (
    <li
      role="treeitem"
      data-page-id={node.id}
      aria-labelledby={labelId}
      aria-current={active ? 'page' : undefined}
      aria-expanded={hasChildren ? expanded : undefined}
      aria-level={depth + 1}
      tabIndex={node.id === stop ? 0 : -1}
      className="rounded-md outline-none focus-visible:ring-2 focus-visible:ring-ring"
    >
      <div
        ref={(element) => {
          setNodeRef(element)
          row.setNodeRef(element)
        }}
        {...listeners}
        data-drop={mark ?? undefined}
        className={cn(
          'group/row relative flex items-center gap-1 rounded-md pr-1 text-sm',
          active ? 'bg-accent font-medium' : 'hover:bg-accent/60',
          isDragging && 'opacity-50',
          mark === 'into' && 'ring-2 ring-primary ring-inset',
        )}
        style={{ paddingInlineStart: `${depth * 12}px` }}
      >
        {(mark === 'before' || mark === 'after') && (
          <span
            aria-hidden
            className={cn(
              'pointer-events-none absolute right-0 h-0.5 rounded bg-primary',
              mark === 'before' ? '-top-0.5' : '-bottom-0.5',
            )}
            // Before the first page of an open branch it stands as far in as that one.
            style={{ left: `${(depth + (mark === 'after' && expanded ? 1 : 0)) * 12 + 24}px` }}
          />
        )}
        {hasChildren ? (
          <button
            type="button"
            tabIndex={-1}
            aria-label={expanded ? t('wiki.tree.collapse') : t('wiki.tree.expand')}
            onClick={() => toggle(node.id)}
            className="flex size-6 shrink-0 items-center justify-center rounded hover:bg-accent"
          >
            <ChevronRight
              aria-hidden
              className={cn(
                'size-4 transition-transform motion-reduce:transition-none',
                expanded && 'rotate-90',
              )}
            />
          </button>
        ) : (
          <span className="size-6 shrink-0" aria-hidden />
        )}
        <Link
          to="/spaces/$spaceId/p/$"
          params={{ spaceId, _splat: node.path }}
          tabIndex={-1}
          className="flex min-w-0 flex-1 items-center gap-1.5 py-1"
        >
          <span id={labelId} className="truncate">
            {node.title}
          </span>
          {isMemory(node) && (
            <Bot
              role="img"
              aria-label={t('wiki.memory.mark')}
              className="size-3.5 shrink-0 text-violet-700 dark:text-violet-300"
            />
          )}
          {node.is_template && (
            <LayoutTemplate
              role="img"
              aria-label={t('wiki.template.mark')}
              className="size-3.5 shrink-0 text-muted-foreground"
            />
          )}
          {node.review_due && (
            <ClipboardCheck
              role="img"
              aria-label={t('wiki.review.due')}
              className="size-3.5 shrink-0 text-amber-700 dark:text-amber-300"
            />
          )}
          {node.status === 'draft' && (
            <FilePen
              role="img"
              aria-label={t('wiki.page.draft')}
              className="size-3.5 shrink-0 text-muted-foreground"
            />
          )}
        </Link>
        {/* By key it is in the page's own menu. */}
        {onCreate && !isMemory(node) && (
          <Button
            variant="ghost"
            size="icon-xs"
            tabIndex={-1}
            aria-label={t('wiki.tree.createBelow', { title: node.title })}
            onClick={() => onCreate(node.id)}
            className="opacity-0 group-hover/row:opacity-100 pointer-coarse:opacity-100"
          >
            <Plus aria-hidden />
          </Button>
        )}
      </div>
      {expanded && (
        <ul role="group" className="flex flex-col gap-0.5">
          {node.children.map((child) => (
            <PageTreeItem key={child.id} node={child} {...shared} depth={depth + 1} />
          ))}
        </ul>
      )}
    </li>
  )
}
