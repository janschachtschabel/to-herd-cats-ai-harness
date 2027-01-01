import type { NodeProps } from '@xyflow/react'
import { cn } from '@/lib/utils'
import { Below, Grips } from './BoardNodes'
import { useBoardContext } from './context'
import type { BoardNode } from './flow'
import { WordsEditor } from './WordsEditor'

/** One sign, as large as its box. */
export function Sticker({
  data: { item },
  selected,
  width = item.w,
  height = item.h,
}: NodeProps<BoardNode>) {
  return (
    <>
      <Grips item={item} selected={selected} keepsShape />
      <div
        aria-hidden
        style={{ fontSize: Math.min(width, height) * 0.78 }}
        className={cn(
          'flex size-full items-center justify-center leading-none select-none',
          item.suggested && 'rounded-sm border-2 border-dashed',
        )}
      >
        {item.text}
      </div>
      <Below item={item} selected={selected} />
    </>
  )
}

/** A picture with its description below it, which is also what is read out. */
export function Picture({ id, data: { item }, selected }: NodeProps<BoardNode>) {
  const { editing, imageUrl } = useBoardContext()
  return (
    <>
      <Grips item={item} selected={selected} keepsShape />
      <div
        className={cn(
          'relative size-full overflow-hidden rounded-sm bg-muted shadow-md',
          item.suggested && 'border-2 border-dashed',
        )}
      >
        <img
          src={imageUrl(id)}
          alt={item.text}
          draggable={false}
          className="size-full object-contain"
        />
        {(item.text || editing === id) && (
          <div className="absolute inset-x-0 bottom-0 bg-popover/90 px-2 py-1 text-sm text-popover-foreground">
            {editing === id ? (
              <WordsEditor item={item} className="block w-full" />
            ) : (
              <span className={cn('block', !selected && 'truncate')}>{item.text}</span>
            )}
          </div>
        )}
      </div>
      <Below item={item} selected={selected} />
    </>
  )
}
