import { Background, ConnectionMode, Panel, ReactFlow, useReactFlow } from '@xyflow/react'
import { useCallback, useEffect, useId, useMemo, useRef, useState, type MouseEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { notifyWithUndo } from '@/lib/undo'
import { PageFocus } from '@/features/shared/focus'
import { accepting, newItem, nudge, reorder, stretch, type Tool } from './actions'
import type { Snapshot } from './api'
import { ConflictDialog } from './ConflictDialog'
import { ConnectDialog } from './ConnectDialog'
import { BoardContext } from './context'
import { fitting, type Item } from './items'
import { onBoardKey } from './keyboard'
import { Problem } from './Problem'
import { SelectionBar } from './SelectionBar'
import { hasRoom } from './store'
import type { BoardSync } from './sync'
import { Tools, Zoom } from './Tools'
import { edgeTypes, FIT, nodeTypes } from './types'
import { UnseenSuggestions } from './UnseenSuggestions'
import { thingAt, useBoardFocus } from './useBoardFocus'
import { useFlow } from './useFlow'
import { useNames } from './useNames'
import { useRoomBelow } from './useRoomBelow'

/** The board itself with its tools. */
export function Surface({
  sync,
  snapshot: { items, conflicts, problem },
  title,
  canEdit,
}: {
  sync: BoardSync
  snapshot: Snapshot
  title: string
  canEdit: boolean
}) {
  const { t } = useTranslation()
  const { screenToFlowPosition } = useReactFlow()
  const frame = useRef<HTMLDivElement>(null)
  useRoomBelow(frame)
  const { focus, onFocus } = useBoardFocus(frame, items)
  const helpId = useId()
  const [writing, setEditing] = useState<string | null>(null)
  // Somebody may delete what she is writing on: then nothing is being written.
  const editing = writing !== null && items.has(writing) ? writing : null
  const [connecting, setConnecting] = useState<string[] | null>(null)
  const [said, setSaid] = useState<string | null>(null)
  const flow = useFlow(sync, items, useNames(items))
  const { selected, setSelected } = flow
  const selection = [...selected].flatMap((id) => items.get(id) ?? [])
  // On an empty board the view stays: it would jump to the first note made.
  const [began] = useState(() => items.size > 0)
  const things = [...items.values()].filter((i) => i.kind !== 'connection')

  useEffect(() => {
    sync.tell = (what) => setSaid(t(`boards.canvas.said.${what}`))
  }, [sync, t])

  const room = (elements: number, connections: number) => {
    const fits = hasRoom(items.values(), { elements, connections })
    setSaid(fits ? null : t('errors.board.full'))
    return fits
  }

  const startEditing = useCallback(
    (id: string) => {
      setSelected(new Set([id]))
      setEditing(id)
    },
    [setSelected],
  )
  const remove = useCallback(
    (wanted: string[]) => {
      const ids = wanted.filter((id) => sync.snapshot().items.has(id))
      if (ids.length === 0) return
      const undo = sync.remove(ids)
      setSelected(new Set())
      focus()
      const count = ids.length
      notifyWithUndo(t, {
        id: 'board-items',
        text: t('boards.canvas.removed', { count }),
        undone: t('boards.canvas.back', { count }),
        undo,
      })
    },
    [focus, setSelected, sync, t],
  )
  const { drop: resized } = flow
  const board = useMemo(
    () => ({
      canEdit,
      editing,
      startEditing,
      stopEditing: (goBack: boolean) => {
        const id = editing
        setEditing(null)
        if (goBack && id) focus(id)
      },
      write: sync.write,
      drop: (item: Item, before: string) => {
        const from = fitting(item.kind, before)
        // Somebody else's words in it stay; hers can be had back.
        if (sync.snapshot().items.get(item.id)?.text !== from) sync.write(item, '', from)
        else if (from) remove([item.id])
        else sync.remove([item.id])
      },
      accept: (ids: string[]) => {
        sync.edit(accepting(sync.snapshot().items, ids))
        focus(ids[0])
      },
      remove,
      resized,
    }),
    [canEdit, editing, focus, remove, resized, startEditing, sync],
  )

  const add = (kind: Tool, around: { x: number; y: number }, beside = false) => {
    if (!room(1, 0)) return
    const id = crypto.randomUUID()
    sync.edit([[id, { op: 'create', item: newItem(items, id, kind, around, beside) }]])
    startEditing(id)
  }
  const addInSight = (kind: Tool) => {
    const { left, top, width, height } = frame.current!.getBoundingClientRect()
    add(kind, screenToFlowPosition({ x: left + width / 2, y: top + height / 2 }), true)
  }
  const connect = (source_id: string, target_id: string) => {
    if (source_id === target_id || !room(0, 1)) return
    const id = crypto.randomUUID()
    sync.edit([[id, { op: 'create', item: { id, kind: 'connection', source_id, target_id } }]])
    setSelected(new Set([id]))
    return id
  }

  /** What a key does applies to all that is selected, if the thing it was pressed on is. */
  const meant = (id: string) => (selected.has(id) ? [...selected] : [id])
  const onDoubleClick = (event: MouseEvent<HTMLElement>) => {
    const on = event.target as HTMLElement
    if (!canEdit || on.closest('button, textarea')) return
    const here = screenToFlowPosition({ x: event.clientX, y: event.clientY })
    const id = thingAt(on)
    if (!id) return void (on.closest('.react-flow__pane') && add('note', here))
    // In a frame there is room for notes: only its name is written on it.
    if (items.get(id)?.kind === 'frame' && !on.closest('[data-frame-name]')) add('note', here)
    else startEditing(id)
  }

  return (
    <PageFocus value={frame}>
      <BoardContext value={board}>
        <Problem
          problem={problem}
          said={said}
          onRetry={sync.retry}
          onDiscard={sync.discard}
          onClose={() => setSaid(null)}
        />
        <p className="sr-only" aria-live="polite">
          {selection.length > 0 && t('boards.canvas.chosen', { count: selection.length })}
        </p>
        <p id={helpId} className="sr-only">
          {t(canEdit ? 'boards.canvas.help' : 'boards.canvas.helpReader')}
        </p>
        <div
          ref={frame}
          role="region"
          aria-label={t('boards.canvas.label', { title })}
          aria-describedby={helpId}
          tabIndex={-1}
          onDoubleClick={onDoubleClick}
          onClick={(event) => {
            const id = (event.target as HTMLElement).closest<HTMLElement>('[data-connection]')
            if (id && !editing) setSelected(new Set([id.dataset.connection!]))
          }}
          onFocus={onFocus}
          onBlur={flow.onBlur}
          onKeyDown={(event) =>
            onBoardKey(event, canEdit, {
              edit: startEditing,
              toggle: (id) =>
                setSelected((old) =>
                  old.has(id) ? new Set([...old].filter((i) => i !== id)) : new Set(old).add(id),
                ),
              bar: (id) => {
                if (!selected.has(id)) setSelected(new Set([id]))
                requestAnimationFrame(() =>
                  frame.current?.querySelector<HTMLElement>('[data-bar] button')?.focus(),
                )
              },
              move: (id, dx, dy) => sync.edit(nudge(items, meant(id), dx, dy)),
              resize: (id, dw, dh) => sync.edit(stretch(items, meant(id), dw, dh)),
              remove: (id) => remove(meant(id)),
              deselect: () => setSelected(new Set()),
            })
          }
          className="board relative min-h-96 overflow-hidden rounded-lg border"
        >
          <UnseenSuggestions
            items={items}
            hidden={selection.length > 0 && !editing}
            onShown={focus}
          />
          <ReactFlow
            nodes={flow.nodes}
            edges={flow.edges}
            nodeTypes={nodeTypes}
            edgeTypes={edgeTypes}
            onNodesChange={flow.onNodesChange}
            onEdgesChange={flow.onEdgesChange}
            onConnectEnd={(event, { fromNode, toNode }) => {
              const { clientX, clientY } =
                'changedTouches' in event ? event.changedTouches[0]! : event
              // Anywhere on a thing will do, not only its small points.
              const to = toNode?.id ?? thingAt(document.elementFromPoint(clientX, clientY))
              if (fromNode && to && items.get(to)?.kind !== 'connection') connect(fromNode.id, to)
            }}
            nodesDraggable={canEdit && editing === null}
            nodesConnectable={canEdit}
            connectionMode={ConnectionMode.Loose}
            connectOnClick={false}
            elevateNodesOnSelect={false}
            zoomOnDoubleClick={false}
            deleteKeyCode={null}
            panActivationKeyCode={null}
            disableKeyboardA11y
            minZoom={0.05}
            maxZoom={2}
            fitView={began}
            fitViewOptions={FIT}
          >
            <Background />
            {things.length === 0 && (
              <Panel
                position="top-center"
                className="pointer-events-none pt-16 text-center text-sm"
              >
                {t(canEdit ? 'boards.canvas.start' : 'boards.canvas.startReader')}
              </Panel>
            )}
            {selection.length > 0 && !editing && (
              <Panel position="top-center" className="z-10 w-max max-w-[calc(100%-1rem)]" data-bar>
                <SelectionBar
                  selection={selection}
                  onColor={(color) =>
                    sync.edit(
                      selection
                        .filter((i) => i.kind === 'note' || i.kind === 'frame')
                        .map((i) => [i.id, { op: 'change', patch: { color } }]),
                    )
                  }
                  onOrder={(to) => sync.edit(reorder(items, selected, to))}
                  onConnect={() =>
                    setConnecting(selection.filter((i) => i.kind !== 'connection').map((i) => i.id))
                  }
                  onBack={() => focus(selection[0]!.id)}
                />
              </Panel>
            )}
            <Zoom />
            {canEdit && (
              <Tools
                onAdd={addInSight}
                onConnect={things.length > 1 ? () => setConnecting([]) : undefined}
              />
            )}
          </ReactFlow>
        </div>
        {connecting && (
          <ConnectDialog
            items={items}
            ends={connecting}
            onClose={() => setConnecting(null)}
            onConnect={(from, to) => {
              setConnecting(null)
              focus(connect(from, to))
            }}
          />
        )}
        {conflicts[0] && !editing && (
          <ConflictDialog
            key={`${conflicts[0].id}:${conflicts[0].mine}`}
            conflict={conflicts[0]}
            onDecide={(text) => {
              const [{ id, theirs }, anew] = [conflicts[0]!, crypto.randomUUID()]
              sync.decide(conflicts[0]!, text, anew)
              focus(theirs === null ? anew : id)
            }}
          />
        )}
      </BoardContext>
    </PageFocus>
  )
}
