import { ReactFlow, ReactFlowProvider, useReactFlow, useViewportStore } from '@xyflow/react'
import { ChevronLeft, ChevronRight, X } from 'lucide-react'
import { useEffect, useEffectEvent, useMemo, useRef, useState, type KeyboardEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import { ToolButton } from '@/features/wiki/collab/ToolButton'
import { BoardContext, useBoardContext } from './context'
import { holdScreen } from './fillScreen'
import type { Item } from './items'
import { scene } from './slides'
import type { BoardSync } from './sync'
import { edgeTypes, nodeTypes } from './types'
import { useFlow } from './useFlow'
import { useNames } from './useNames'
import { VoteButtons } from './VoteButtons'
import { mayVote } from './votes'

const BACK = ['ArrowLeft', 'ArrowUp', 'PageUp']
const ON = ['ArrowRight', 'ArrowDown', 'PageDown', ' ']

/** Frames one after another, each as large as the screen. Nothing can be changed here;
 *  whoever looks may still vote. */
export function Presentation({
  sync,
  items,
  ids,
  start,
  said,
  onEnd,
}: {
  sync: BoardSync
  items: ReadonlyMap<string, Item>
  ids: string[]
  start: number
  said: string | null
  onEnd: () => void
}) {
  const { t } = useTranslation()
  // What somebody deletes meanwhile is passed over.
  const there = ids.filter((id) => items.get(id)?.kind === 'frame')
  const [current, setCurrent] = useState(ids[start]!)
  const before = ids.slice(0, ids.indexOf(current)).filter((id) => there.includes(id)).length
  const at = Math.min(there.includes(current) ? there.indexOf(current) : before, there.length - 1)
  const id = there[at]
  const go = (to: number) => setCurrent(there[Math.min(Math.max(to, 0), there.length - 1)]!)

  const end = useEffectEvent(onEnd)
  useEffect(() => {
    if (!id) end()
  }, [id])
  useEffect(() => {
    // Escape leaves the full screen without telling the page of the key.
    const left = () => void (document.fullscreenElement || end())
    document.addEventListener('fullscreenchange', left)
    const letGo = holdScreen()
    return () => {
      document.removeEventListener('fullscreenchange', left)
      letGo()
    }
  }, [])

  const board = useBoardContext()
  const looking = useMemo(() => ({ ...board, canEdit: false, editing: null }), [board])
  const shown = useMemo(() => (id ? scene(items, id) : new Map<string, Item>()), [id, items])

  const onKeyDown = (event: KeyboardEvent<HTMLElement>) => {
    const on = event.target as HTMLElement
    // A menu's keys, and the space that presses a button, are theirs.
    if (!event.currentTarget.contains(on) || event.ctrlKey || event.metaKey || event.altKey) return
    if (event.key === ' ' && on.closest('button')) return
    if (ON.includes(event.key)) go(at + 1)
    else if (BACK.includes(event.key)) go(at - 1)
    else if (event.key === 'Home') go(0)
    else if (event.key === 'End') go(there.length - 1)
    else return
    event.preventDefault()
  }
  if (!id) return null
  const name = items.get(id)!.text || t('boards.canvas.empty.frame')
  return (
    <Dialog open onOpenChange={onEnd}>
      <DialogContent
        showCloseButton={false}
        onKeyDown={onKeyDown}
        // Not a button: its hint would take the first Escape.
        onOpenAutoFocus={(event) => {
          event.preventDefault()
          ;(event.currentTarget as HTMLElement).focus()
        }}
        className="board inset-0 flex h-dvh max-w-none translate-none flex-col gap-0 rounded-none bg-background p-0 ring-0 duration-0 sm:max-w-none"
      >
        <DialogTitle className="sr-only">{t('boards.canvas.play.title')}</DialogTitle>
        <DialogDescription className="sr-only">{t('boards.canvas.play.help')}</DialogDescription>
        <BoardContext value={looking}>
          <ReactFlowProvider key={id}>
            <Slide sync={sync} items={shown} frame={items.get(id)!} />
          </ReactFlowProvider>
        </BoardContext>
        {said && (
          <p role="status" className="px-4 pb-2 text-center text-sm">
            {said}
          </p>
        )}
        <div
          role="toolbar"
          aria-label={t('boards.canvas.play.label')}
          className="flex items-center justify-center gap-2 border-t p-2"
        >
          <ToolButton
            label={t('boards.canvas.play.back')}
            icon={ChevronLeft}
            aria-disabled={at === 0}
            className="aria-disabled:opacity-40"
            onClick={() => go(at - 1)}
          />
          <p aria-live="polite" className="min-w-0 truncate text-sm">
            <span className="tabular-nums">
              {t('boards.canvas.play.at', { at: at + 1, of: there.length })}
            </span>{' '}
            {name}
          </p>
          <ToolButton
            label={t('boards.canvas.play.next')}
            icon={ChevronRight}
            aria-disabled={at === there.length - 1}
            className="aria-disabled:opacity-40"
            onClick={() => go(at + 1)}
          />
          <Button type="button" size="sm" variant="outline" onClick={onEnd}>
            <X aria-hidden />
            {t('boards.canvas.play.end')}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  )
}

/** One frame with what lies in it, always as large as there is room. */
function Slide({
  sync,
  items,
  frame,
}: {
  sync: BoardSync
  items: ReadonlyMap<string, Item>
  frame: Item
}) {
  const { t } = useTranslation()
  const { fitBounds } = useReactFlow()
  const flow = useFlow(sync, items, useNames(items))
  const region = useRef<HTMLDivElement>(null)
  const room = useViewportStore(({ width, height }) => (width && height ? width / height : 0))
  const { x, y, w, h } = frame
  useEffect(() => {
    if (room) void fitBounds({ x, y, width: w, height: h }, { padding: 0.06 })
  }, [fitBounds, room, x, y, w, h])
  const [one] = [...flow.selected].flatMap((id) => items.get(id) ?? [])
  const onKeyDown = (event: KeyboardEvent<HTMLElement>) => {
    const on = event.target as HTMLElement
    if (event.key !== 'Enter' || !on.matches('.react-flow__node')) return
    flow.setSelected(new Set([on.dataset.id!]))
    requestAnimationFrame(() =>
      region.current?.querySelector<HTMLElement>('[data-bar] button')?.focus(),
    )
  }
  return (
    <div ref={region} className="flex min-h-0 flex-1 flex-col" onKeyDown={onKeyDown}>
      <div className="min-h-0 flex-1">
        <ReactFlow
          nodes={flow.nodes}
          edges={flow.edges}
          nodeTypes={nodeTypes}
          edgeTypes={edgeTypes}
          onNodesChange={flow.onNodesChange}
          nodesDraggable={false}
          nodesConnectable={false}
          edgesFocusable={false}
          elementsSelectable
          elevateNodesOnSelect={false}
          panOnDrag={false}
          zoomOnScroll={false}
          zoomOnPinch={false}
          zoomOnDoubleClick={false}
          preventScrolling={false}
          multiSelectionKeyCode={null}
          deleteKeyCode={null}
          panActivationKeyCode={null}
          disableKeyboardA11y
          minZoom={0.02}
          maxZoom={6}
        />
      </div>
      <div data-bar className="flex h-11 shrink-0 items-center justify-center text-sm">
        {one && mayVote(one) ? (
          <VoteBar item={one} />
        ) : (
          <p className="text-muted-foreground">{t('boards.canvas.play.vote')}</p>
        )}
      </div>
    </div>
  )
}

function VoteBar({ item }: { item: Item }) {
  const { t } = useTranslation()
  return (
    <div
      role="toolbar"
      aria-label={t('boards.canvas.votes.label')}
      className="flex gap-1 rounded-lg border bg-popover p-1 shadow-sm"
    >
      <VoteButtons item={item} />
    </div>
  )
}
