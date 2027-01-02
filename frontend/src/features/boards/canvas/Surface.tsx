import { Background, ConnectionMode, Panel, ReactFlow, useReactFlow } from '@xyflow/react'
import { useId, useRef, useState, type DragEvent, type MouseEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { PageFocus } from '@/features/shared/focus'
import { nudge, reorder, stretch } from './actions'
import type { Snapshot } from './api'
import { ConflictDialog } from './ConflictDialog'
import { ConnectDialog } from './ConnectDialog'
import { BoardContext } from './context'
import type { Extras } from './extras'
import { onBoardKey } from './keyboard'
import { fillScreen } from './fillScreen'
import { Presentation } from './Presentation'
import { Problem } from './Problem'
import { ResultsDialog } from './ResultsDialog'
import { SelectionBar } from './SelectionBar'
import { asTheyLie, placeAt, slides } from './slides'
import type { BoardSync } from './sync'
import { Tools, View } from './Tools'
import { edgeTypes, FIT, nodeTypes } from './types'
import { UnseenSuggestions } from './UnseenSuggestions'
import { useBoard } from './useBoard'
import { thingAt, thingUnder } from './useBoardFocus'
import { usePastedImages } from './usePastedImages'
import { useRoomBelow } from './useRoomBelow'

/** The board itself with its tools. */
export function Surface({
  sync,
  extras,
  snapshot: { items, conflicts, problem },
  title,
  canEdit,
}: {
  sync: BoardSync
  extras: Extras
  snapshot: Snapshot
  title: string
  canEdit: boolean
}) {
  const { t } = useTranslation()
  const { screenToFlowPosition, fitView } = useReactFlow()
  const frame = useRef<HTMLDivElement>(null)
  useRoomBelow(frame)
  const helpId = useId()
  const on = useBoard(sync, extras, items, frame, canEdit)
  const { flow, board, focus } = on
  const { editing, startEditing, remove } = board
  const { selected, setSelected } = flow
  const [connecting, setConnecting] = useState<{ ends: string[]; line?: string } | null>(null)
  const [results, setResults] = useState(false)
  const [playing, setPlaying] = useState<ReturnType<typeof slides> | null>(null)
  const selection = [...selected].flatMap((id) => items.get(id) ?? [])
  // On an empty board the view stays: it would jump to the first note made.
  const [began] = useState(() => items.size > 0)
  const all = [...items.values()]
  const things = all.filter((i) => i.kind !== 'connection')
  const addImages = (files: File[], around = on.inSight()) => on.addImages(files, around)
  usePastedImages(canEdit && !playing, addImages)

  const at = selection.length === 1 ? on.order.get(selection[0]!.id) : undefined
  const given = things.some((i) => i.slide > 0)
  const place = at ? { at, of: on.order.size, given } : null

  /** What a key does applies to all that is selected, if the thing it was pressed on is. */
  const meant = (id: string) => (selected.has(id) ? [...selected] : [id])
  const onDoubleClick = (event: MouseEvent<HTMLElement>) => {
    const target = event.target as HTMLElement
    if (!canEdit || target.closest('button, textarea')) return
    const here = screenToFlowPosition({ x: event.clientX, y: event.clientY })
    const id = thingAt(target)
    if (!id) return void (target.closest('.react-flow__pane') && on.add('note', here))
    // In a frame there is room for notes: only its name is written on it.
    if (items.get(id)?.kind === 'frame' && !target.closest('[data-frame-name]'))
      on.add('note', here)
    else startEditing(id)
  }
  const onDrop = (event: DragEvent<HTMLElement>) => {
    if (!event.dataTransfer.types.includes('Files')) return
    event.preventDefault() // the browser would leave the page for the file
    // All of them: one that is no picture is named.
    const files = [...event.dataTransfer.files]
    if (canEdit && files.length > 0)
      addImages(files, screenToFlowPosition({ x: event.clientX, y: event.clientY }))
  }

  return (
    <PageFocus value={frame}>
      <BoardContext value={board}>
        <Problem
          problem={problem}
          said={on.said}
          onRetry={sync.retry}
          onDiscard={sync.discard}
          onClose={on.hush}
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
          onDragOver={(event) =>
            event.dataTransfer.types.includes('Files') && event.preventDefault()
          }
          onDrop={onDrop}
          onFocus={on.onFocus}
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
          className="board @container relative min-h-96 overflow-hidden rounded-lg border"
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
              const to = toNode?.id ?? thingUnder(clientX, clientY)
              if (fromNode && to) on.connect(fromNode.id, to)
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
                    setConnecting({
                      ends: selection.filter((i) => i.kind !== 'connection').map((i) => i.id),
                    })
                  }
                  onLead={() => {
                    const { id, source_id, target_id } = selection[0]!
                    setConnecting({ ends: [source_id!, target_id!], line: id })
                  }}
                  place={place}
                  onPlace={(to) =>
                    sync.edit(to ? placeAt(items, selection[0]!.id, to) : asTheyLie(items))
                  }
                  onBack={() => focus(selection[0]!.id)}
                />
              </Panel>
            )}
            <View
              onPlay={
                things.some((i) => i.kind === 'frame')
                  ? () => {
                      fillScreen()
                      setPlaying(slides(items, selected))
                    }
                  : undefined
              }
              onResults={
                things.some((i) => i.votes.length > 0) ? () => setResults(true) : undefined
              }
            />
            {canEdit && (
              <Tools
                onAdd={(kind) => on.add(kind, on.inSight(), true)}
                onSticker={on.addSticker}
                onImages={addImages}
                onConnect={things.length > 1 ? () => setConnecting({ ends: [] }) : undefined}
              />
            )}
          </ReactFlow>
        </div>
        {connecting && (
          <ConnectDialog
            items={items}
            ends={connecting.ends}
            lead={connecting.line !== undefined}
            onClose={() => setConnecting(null)}
            onConnect={(from, to) => {
              setConnecting(null)
              const { line } = connecting
              if (line && items.has(line))
                sync.edit([[line, { op: 'change', patch: { source_id: from, target_id: to } }]])
              focus(line ?? on.connect(from, to))
            }}
          />
        )}
        {results && (
          <ResultsDialog
            items={items}
            onClose={() => setResults(false)}
            onShow={(id) => {
              setResults(false)
              void fitView({ nodes: [{ id }], ...FIT })
              on.choose(id)
            }}
            onClear={canEdit ? async () => sync.take((await extras.clearVotes()).items) : undefined}
          />
        )}
        {playing && (
          <Presentation
            sync={sync}
            items={items}
            {...playing}
            said={on.said}
            onEnd={() => setPlaying(null)}
          />
        )}
        {conflicts[0] && !editing && !playing && (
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
