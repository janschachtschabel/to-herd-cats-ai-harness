// Ported-from: to-herd-cats-ai@46352bb:frontend/src/features/wiki/PageTree.tsx
import { Link, useParams } from '@tanstack/react-router'
import { Bot, ChevronRight, ClipboardCheck, FilePen, Plus } from 'lucide-react'
import { useMemo, useState, type KeyboardEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import type { TreeNode } from '@/lib/api'
import { cn } from '@/lib/utils'
import { buildTree, isMemory, type TreeItem, withTitle } from './tree'
import { useFolding } from './useFolding'
import { useWiki } from './WikiContext'

const ITEM = '[role="treeitem"]'
/** Fewer pages are found at a glance. */
const FILTER_FROM = 8
const NOTHING: ReadonlySet<string> = new Set()

/** The pages not folded away. */
function visibleIds(tree: readonly TreeItem[], collapsed: ReadonlySet<string>): Set<string> {
  return new Set(
    tree.flatMap((node) => [
      node.id,
      ...(collapsed.has(node.id) ? [] : visibleIds(node.children, collapsed)),
    ]),
  )
}

/** The space's pages as an ARIA tree: Up/Down move, Right/Left open/close or step
 *  in/out, Home/End jump, Enter opens the page. One item is in the tab order. */
export function PageTree({
  spaceId,
  nodes,
  label,
}: {
  spaceId: string
  nodes: TreeNode[]
  /** The tree's accessible name (default: "Seiten"). */
  label?: string
}) {
  const { t } = useTranslation()
  const { me, abilities, createPage } = useWiki()
  const activePath = useParams({ strict: false, select: (p) => p._splat ?? null })
  const activeId = nodes.find((node) => node.path === activePath)?.id
  const [folded, fold] = useFolding(me?.user.id ?? '', spaceId, nodes, activeId)
  const [text, setText] = useState('')
  const filtering = text.trim() !== ''
  // While filtering everything found is open; what one folds then is forgotten with it.
  const [shut, setShut] = useState<ReadonlySet<string>>(NOTHING)
  const collapsed = filtering ? shut : folded
  const tree = useMemo(() => buildTree(withTitle(nodes, text)), [nodes, text])

  const toggle = (id: string, open = collapsed.has(id)) => {
    if (!filtering) return fold(id, !open)
    const next = new Set(shut)
    if (open) next.delete(id)
    else next.add(id)
    setShut(next)
  }

  // One page is in the tab order: the one last reached by key, else the open one, else the
  // first, as far as it is to be seen.
  const [reached, setReached] = useState<string>()
  const visible = visibleIds(tree, collapsed)
  const stop = [reached, activeId].find((id) => id && visible.has(id)) ?? tree[0]?.id

  function onKeyDown(event: KeyboardEvent<HTMLUListElement>) {
    const current = (event.target as HTMLElement).closest<HTMLElement>(ITEM)
    if (!current) return
    const items = Array.from(event.currentTarget.querySelectorAll<HTMLElement>(ITEM))
    const index = items.indexOf(current)
    const id = current.dataset.pageId!
    const expandable = current.getAttribute('aria-expanded') !== null
    const expanded = current.getAttribute('aria-expanded') === 'true'
    const focus = (el: HTMLElement | null | undefined) => {
      if (!el) return
      setReached(el.dataset.pageId)
      el.focus()
    }
    switch (event.key) {
      case 'ArrowDown':
        focus(items[index + 1])
        break
      case 'ArrowUp':
        focus(items[index - 1])
        break
      case 'ArrowRight':
        if (expandable && !expanded) toggle(id, true)
        else if (expanded) focus(items[index + 1])
        break
      case 'ArrowLeft':
        if (expanded) toggle(id, false)
        else focus(current.parentElement?.closest<HTMLElement>(ITEM))
        break
      case 'Home':
        focus(items[0])
        break
      case 'End':
        focus(items[items.length - 1])
        break
      case 'Enter':
        current.querySelector<HTMLAnchorElement>('a')?.click()
        break
      default:
        return
    }
    event.preventDefault()
  }

  return (
    <>
      {nodes.length >= FILTER_FROM && (
        <Input
          type="search"
          aria-label={t('wiki.tree.filter')}
          placeholder={t('wiki.tree.filterHint')}
          value={text}
          onChange={(event) => {
            setText(event.target.value)
            setShut(NOTHING)
          }}
          className="mb-2 h-8"
        />
      )}
      {tree.length === 0 && (
        <p role="status" className="text-sm text-muted-foreground">
          {t('wiki.tree.noMatch')}
        </p>
      )}
      <ul
        role="tree"
        aria-label={label ?? t('wiki.tree.title')}
        className="flex flex-col gap-0.5"
        hidden={tree.length === 0}
        onKeyDown={onKeyDown}
      >
        {tree.map((node) => (
          <Item
            key={node.id}
            node={node}
            spaceId={spaceId}
            activePath={activePath}
            collapsed={collapsed}
            toggle={toggle}
            onCreate={abilities.create ? (parentId) => createPage({ parentId }) : undefined}
            depth={0}
            stop={stop}
          />
        ))}
      </ul>
    </>
  )
}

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
}

function Item({ node, ...shared }: ItemProps) {
  const { spaceId, activePath, collapsed, toggle, onCreate, depth, stop } = shared
  const { t } = useTranslation()
  const hasChildren = node.children.length > 0
  const expanded = hasChildren && !collapsed.has(node.id)
  const active = node.path === activePath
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
        className={cn(
          'group/row flex items-center gap-1 rounded-md pr-1 text-sm',
          active ? 'bg-accent font-medium' : 'hover:bg-accent/60',
        )}
        style={{ paddingInlineStart: `${depth * 12}px` }}
      >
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
            <Item key={child.id} node={child} {...shared} depth={depth + 1} />
          ))}
        </ul>
      )}
    </li>
  )
}
