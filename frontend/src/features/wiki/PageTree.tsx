// Ported-from: to-herd-cats-ai@46352bb:frontend/src/features/wiki/PageTree.tsx
import { useParams } from '@tanstack/react-router'
import { useMemo, useState, type KeyboardEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Input } from '@/components/ui/input'
import type { TreeNode } from '@/lib/api'
import { TreeDrag } from './move/TreeDrag'
import { PageTreeItem } from './PageTreeItem'
import { buildTree, type TreeItem, withTitle } from './tree'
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
  arrange = false,
}: {
  spaceId: string
  nodes: TreeNode[]
  /** The tree's accessible name (default: "Seiten"). */
  label?: string
  /** Whether it is the whole tree, whose pages the mouse may put in another order. */
  arrange?: boolean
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

  const movable = arrange && abilities.edit && !filtering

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

  const list = (
    <ul
      role="tree"
      aria-label={label ?? t('wiki.tree.title')}
      className="flex flex-col gap-0.5"
      hidden={tree.length === 0}
      onKeyDown={onKeyDown}
    >
      {tree.map((node) => (
        <PageTreeItem
          key={node.id}
          node={node}
          spaceId={spaceId}
          activePath={activePath}
          collapsed={collapsed}
          toggle={toggle}
          onCreate={abilities.create ? (parentId) => createPage({ parentId }) : undefined}
          depth={0}
          stop={stop}
          movable={movable}
        />
      ))}
    </ul>
  )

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
      {movable ? (
        <TreeDrag
          spaceId={spaceId}
          nodes={nodes}
          isOpen={(id) => (nodes.some((n) => n.parent_id === id) ? !collapsed.has(id) : null)}
          unfold={(id) => toggle(id, true)}
        >
          {list}
        </TreeDrag>
      ) : (
        list
      )}
    </>
  )
}
