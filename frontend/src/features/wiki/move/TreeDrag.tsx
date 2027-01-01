import {
  DndContext,
  DragOverlay,
  MouseSensor,
  useSensor,
  useSensors,
  type Collision,
  type CollisionDetection,
  type DragEndEvent,
  type DragMoveEvent,
} from '@dnd-kit/core'
import { useEffect, useState, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import type { TreeNode } from '@/lib/api'
import { DropMark } from './dropMark'
import { dropAt, sideAt, type Over } from './treeDrop'
import { useDropPage } from './useDropPage'

/** So long the pointer rests on a folded page before it opens. */
const OPENS_AFTER = 600
const SILENT = {
  onDragStart: () => undefined,
  onDragOver: () => undefined,
  onDragEnd: () => undefined,
  onDragCancel: () => undefined,
}

/** The row at the pointer's height, and which part of it. */
const rowAtPointer: CollisionDetection = ({
  pointerCoordinates: at,
  droppableContainers,
  droppableRects,
}) => {
  if (!at) return []
  for (const { id } of droppableContainers) {
    const rect = droppableRects.get(id)
    if (!rect || at.y < rect.top || at.y >= rect.bottom) continue
    if (at.x < rect.left || at.x > rect.right) continue
    const hit: Collision = { id, data: { side: sideAt((at.y - rect.top) / rect.height) } }
    return [hit]
  }
  return []
}

function overOf({ collisions }: DragMoveEvent | DragEndEvent): Over | null {
  const hit = collisions?.[0]
  return hit ? { id: String(hit.id), side: hit.data?.side } : null
}

/** Lets one drag the pages of the tree within with the mouse. By key and by touch a page
 *  moves through „Verschieben“ in its menu, so nothing is said of dragging. */
export function TreeDrag({
  spaceId,
  nodes,
  isOpen,
  unfold,
  children,
}: {
  spaceId: string
  nodes: readonly TreeNode[]
  /** Whether a page's own pages are to be seen; null where it has none. */
  isOpen: (id: string) => boolean | null
  unfold: (id: string) => void
  children: ReactNode
}) {
  const sensors = useSensors(useSensor(MouseSensor, { activationConstraint: { distance: 6 } }))
  const [dragged, setDragged] = useState<string | null>(null)
  const [over, setOver] = useState<Over | null>(null)
  const drop = useDropPage(spaceId, nodes)
  const placeFor = (id: string, at: Over | null) =>
    at && dropAt(nodes, id, at, { open: isOpen(at.id) === true })
  const allowed = dragged !== null && over !== null && placeFor(dragged, over) !== null

  const waiting = over?.side === 'into' && isOpen(over.id) === false ? over.id : null
  useEffect(() => {
    if (!waiting || waiting === dragged) return
    const timer = setTimeout(() => unfold(waiting), OPENS_AFTER)
    return () => clearTimeout(timer)
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `unfold` is new each render
  }, [waiting, dragged])

  const end = () => {
    setDragged(null)
    setOver(null)
  }
  return (
    <DndContext
      sensors={sensors}
      collisionDetection={rowAtPointer}
      onDragStart={({ active }) => setDragged(String(active.id))}
      onDragMove={(event) => {
        const next = overOf(event)
        setOver((was) => (was?.id === next?.id && was?.side === next?.side ? was : next))
      }}
      onDragEnd={(event) => {
        const id = String(event.active.id)
        const place = placeFor(id, overOf(event))
        end()
        if (place) drop.mutate({ id, place })
      }}
      onDragCancel={end}
      accessibility={{ announcements: SILENT, screenReaderInstructions: { draggable: '' } }}
    >
      <DropMark value={allowed ? over : null}>{children}</DropMark>
      {createPortal(
        <DragOverlay dropAnimation={null}>
          {dragged && (
            <span className="ml-28 inline-block max-w-64 translate-y-5 cursor-grabbing truncate rounded-md border bg-popover px-2 py-1 text-sm shadow-md">
              {nodes.find((node) => node.id === dragged)?.title}
            </span>
          )}
        </DragOverlay>,
        document.body,
      )}
    </DndContext>
  )
}
