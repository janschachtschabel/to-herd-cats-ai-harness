import { Handle, NodeResizer, Position, useViewportStore, type NodeProps } from '@xyflow/react'
import { useTranslation } from 'react-i18next'
import { cn } from '@/lib/utils'
import { LEAST } from './actions'
import { useBoardContext } from './context'
import { authorName } from './useNames'
import type { BoardNode } from './flow'
import { fontSize } from './geometry'
import { SIZE, type Item } from './items'
import { SuggestionButtons } from './SuggestionButtons'
import { VoteChips } from './VoteChips'
import { WordsEditor } from './WordsEditor'

/** Pixels on the screen: on anything smaller the corners lie outside, as within they would
 *  leave no place to move it by. */
const ROOM_FOR_CORNERS = 44
const SIDES = [Position.Top, Position.Right, Position.Bottom, Position.Left]

/** What every thing on a board has: corners to pull and a point on each side to begin a
 *  connection from. */
export function Grips({
  item,
  selected,
  keepsShape,
}: {
  item: Item
  selected: boolean
  keepsShape?: boolean
}) {
  const { canEdit, editing, resized } = useBoardContext()
  const small = useViewportStore(
    (s) => Math.min(item.w, item.h) * s.transform[2] < ROOM_FOR_CORNERS,
  )
  return (
    <>
      {canEdit && (
        <NodeResizer
          isVisible={selected && editing === null}
          handleClassName={cn(small && 'outside')}
          lineClassName={cn(small && 'outside')}
          keepAspectRatio={keepsShape}
          minWidth={LEAST}
          minHeight={LEAST}
          maxWidth={SIZE.max}
          maxHeight={SIZE.max}
          onResizeEnd={resized}
        />
      )}
      {SIDES.map((side) => (
        <Handle
          key={side}
          id={side}
          type="source"
          position={side}
          isConnectable={canEdit}
          className={cn('board-handle', !canEdit && 'invisible')}
          aria-hidden
        />
      ))}
    </>
  )
}

/** What stands below a thing: the votes on its lower edge, and that it is a suggestion. */
export function Below({ item, selected }: { item: Item; selected: boolean }) {
  return (
    <>
      <VoteChips item={item} selected={selected} />
      <Suggested item={item} />
    </>
  )
}

function Suggested({ item }: { item: Item }) {
  const { t } = useTranslation()
  const { canEdit } = useBoardContext()
  if (!item.suggested) return null
  return (
    <div className="absolute top-full left-0 z-10 mt-4 flex w-max flex-col gap-1 rounded-md border bg-popover p-1.5 text-xs text-popover-foreground">
      <span>{t('boards.canvas.suggestedBy', { name: authorName(t, item.author) })}</span>
      {canEdit && <SuggestionButtons ids={[item.id]} />}
    </div>
  )
}

/** A sticky note, or free text without the paper. */
export function Words({
  id,
  data: { item },
  selected,
  width = item.w,
  height = item.h,
}: NodeProps<BoardNode>) {
  const { editing } = useBoardContext()
  const style = { fontSize: fontSize(item.text, { w: width, h: height }) }
  const note = item.kind === 'note'
  return (
    <>
      <Grips item={item} selected={selected} />
      <div
        data-color={note ? item.color : undefined}
        className={cn(
          'size-full overflow-hidden rounded-sm',
          note && 'board-note shadow-md',
          item.suggested && 'border-2 border-dashed border-current/60',
        )}
      >
        {editing === id ? (
          <WordsEditor item={item} style={style} className="size-full p-3 leading-[1.3]" />
        ) : (
          // The wheel moves through words that do not fit only once the note is selected.
          <div
            style={style}
            className={cn(
              'size-full p-3 leading-[1.3] wrap-anywhere whitespace-pre-wrap',
              selected ? 'nowheel overflow-y-auto' : 'overflow-hidden',
            )}
          >
            {item.text}
          </div>
        )}
      </div>
      <Below item={item} selected={selected} />
    </>
  )
}

/** An area with a name: what lies in it moves with it. */
export function Frame({ id, data: { item, number }, selected }: NodeProps<BoardNode>) {
  const { t } = useTranslation()
  const { editing } = useBoardContext()
  return (
    <>
      <Grips item={item} selected={selected} />
      <div
        data-color={item.color}
        className={cn(
          'board-frame size-full rounded-lg border-2',
          item.suggested && 'border-dashed',
        )}
      >
        <div
          data-frame-name
          className="flex items-center gap-2 px-3 py-2 text-lg leading-tight font-medium"
        >
          {number && (
            // Its place when the frames are played; read out with the frame's name.
            <span
              aria-hidden
              data-frame-number
              className="h-7 min-w-7 shrink-0 rounded-full border border-foreground/40 bg-background px-1.5 text-center text-base leading-6.5 tabular-nums"
            >
              {number}
            </span>
          )}
          {editing === id ? (
            <WordsEditor item={item} className="block w-full" />
          ) : (
            <span className={cn('block min-w-0 truncate', !item.text && 'text-muted-foreground')}>
              {item.text || t('boards.canvas.kinds.frame')}
            </span>
          )}
        </div>
      </div>
      <Below item={item} selected={selected} />
    </>
  )
}
