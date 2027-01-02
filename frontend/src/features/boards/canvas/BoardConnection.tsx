import { BaseEdge, EdgeLabelRenderer, useInternalNode, type EdgeProps } from '@xyflow/react'
import { useState } from 'react'
import { cn } from '@/lib/utils'
import { ArrowEnds, type Pulled } from './ArrowEnds'
import { useBoardContext } from './context'
import type { BoardEdge } from './flow'
import { lineBetween, type Box } from './geometry'
import { WordsEditor } from './WordsEditor'

function useBox(id: string): Box | null {
  const node = useInternalNode(id)
  if (!node) return null
  const { x, y } = node.internals.positionAbsolute
  return { x, y, w: node.measured.width ?? 0, h: node.measured.height ?? 0 }
}

/** An arrow from one thing to another, with words if somebody gave it some. */
export function BoardConnection({
  id,
  source,
  target,
  data,
  selected,
  markerEnd,
}: EdgeProps<BoardEdge>) {
  const { canEdit, editing } = useBoardContext()
  const [pulled, setPulled] = useState<Pulled | null>(null)
  const [from, to] = [useBox(source), useBox(target)]
  if (!from || !to || !data) return null
  const free = pulled && { ...pulled.at, w: 0, h: 0 }
  const { start, end, half } = lineBetween(
    pulled?.end === 'source_id' ? free! : from,
    pulled?.end === 'target_id' ? free! : to,
  )
  const { item } = data
  const writing = editing === id
  return (
    <>
      <BaseEdge
        id={id}
        path={`M ${start.x},${start.y} L ${end.x},${end.y}`}
        markerEnd={markerEnd}
        style={{ strokeWidth: 2, strokeDasharray: item.suggested ? '6 6' : undefined }}
      />
      {(item.text || writing) && (
        <EdgeLabelRenderer>
          <div
            // The arrow itself is read out with these words.
            aria-hidden={!writing}
            data-connection={id}
            style={{ transform: `translate(-50%, -50%) translate(${half.x}px, ${half.y}px)` }}
            className={cn(
              'nodrag nopan pointer-events-auto absolute max-w-60 rounded border bg-background px-1.5 py-0.5 text-center text-sm wrap-anywhere',
              selected && 'border-ring',
              item.suggested && 'border-dashed',
            )}
          >
            {writing ? <WordsEditor item={item} className="block w-48" /> : item.text}
          </div>
        </EdgeLabelRenderer>
      )}
      {selected && canEdit && editing === null && (
        <EdgeLabelRenderer>
          <ArrowEnds id={id} start={start} tip={end} pulled={pulled} onPull={setPulled} />
        </EdgeLabelRenderer>
      )}
    </>
  )
}
