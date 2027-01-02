import { useReactFlow, useViewportStore } from '@xyflow/react'
import { useEffect, useEffectEvent, type PointerEvent } from 'react'
import { useBoardContext } from './context'
import { apart, type Point } from './geometry'
import type { End } from './items'
import { thingUnder } from './useBoardFocus'

/** On the screen the two grips lie at least so far from each other, in pixels. */
const ROOM = 36

/** The end of an arrow that is being pulled, and where it is now. */
export interface Pulled {
  end: End
  at: Point
}

/** The two ends of a chosen arrow, to be pulled to another thing. As large on the screen at
 *  any zoom; the keyboard's way is the dialog in the bar. */
export function ArrowEnds({
  id,
  start,
  tip,
  pulled,
  onPull,
}: {
  id: string
  start: Point
  tip: Point
  pulled: Pulled | null
  onPull: (pulled: Pulled | null) => void
}) {
  const { lead } = useBoardContext()
  const { screenToFlowPosition } = useReactFlow()
  const zoom = useViewportStore((s) => s.transform[2])
  const onKey = useEffectEvent((event: KeyboardEvent) => {
    if (event.key !== 'Escape') return
    event.stopPropagation()
    onPull(null)
  })
  const pulling = pulled !== null
  useEffect(() => {
    if (!pulling) return
    window.addEventListener('keydown', onKey, true)
    return () => window.removeEventListener('keydown', onKey, true)
  }, [pulling])

  const [from, to] = pulled ? [start, tip] : apart(start, tip, ROOM / zoom)
  const here = (event: PointerEvent) =>
    screenToFlowPosition({ x: event.clientX, y: event.clientY }, { snapToGrid: false })
  const grip = (end: End, at: Point) => (
    <div
      aria-hidden
      data-arrow-end={end}
      onPointerDown={(event) => {
        if (event.button !== 0 || !event.isPrimary) return
        event.stopPropagation()
        event.currentTarget.setPointerCapture(event.pointerId)
        onPull({ end, at: here(event) })
      }}
      onPointerMove={(event) => {
        if (pulled?.end === end) onPull({ end, at: here(event) })
      }}
      onPointerUp={(event) => {
        if (pulled?.end !== end) return
        onPull(null)
        lead(id, end, thingUnder(event.clientX, event.clientY))
      }}
      onPointerCancel={() => onPull(null)}
      style={{
        transform: `translate(-50%, -50%) translate(${at.x}px, ${at.y}px) scale(${1 / zoom})`,
      }}
      className="nodrag nopan pointer-events-auto absolute z-10 flex size-8 cursor-grab touch-none items-center justify-center rounded-full active:cursor-grabbing"
    >
      <span className="size-3.5 rounded-full border-2 border-ring bg-background" />
    </div>
  )
  return (
    <>
      {grip('source_id', from)}
      {grip('target_id', to)}
    </>
  )
}
