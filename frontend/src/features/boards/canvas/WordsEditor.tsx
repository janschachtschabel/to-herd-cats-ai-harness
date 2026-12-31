import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { useTranslation } from 'react-i18next'
import { cn } from '@/lib/utils'
import { useBoardContext } from './context'
import { hasLines, textMax, type Item } from './items'

/** The words of one item being written. Whatever ends it keeps them: clicking elsewhere,
 *  Escape, leaving the page, or somebody deleting the item meanwhile. */
export function WordsEditor({
  item,
  className,
  style,
}: {
  item: Item
  className?: string
  style?: CSSProperties
}) {
  const { t } = useTranslation()
  const { write, stopEditing, drop } = useBoardContext()
  const [draft, setDraft] = useState(item.text)
  // For whatever ends it, also after the last drawing: what is typed, and over what.
  const at = useRef({ item, typed: item.text, over: item.text, ended: false })

  const [keep] = useState(() => () => {
    const { item, typed, over } = at.current
    if (typed === over) return
    at.current.over = typed
    write(item, typed, over)
  })
  useEffect(() => {
    // In the capturing phase: before the board looks what is not stored yet.
    const leaving = ['beforeunload', 'visibilitychange']
    for (const event of leaving) window.addEventListener(event, keep, true)
    return () => {
      for (const event of leaving) window.removeEventListener(event, keep, true)
      keep()
    }
  }, [keep])

  const finish = (goBack: boolean) => {
    if (at.current.ended) return
    at.current.ended = true
    // Free text without words would be nothing to see or to catch.
    if (item.kind === 'text' && !draft.trim()) {
      const { over } = at.current
      at.current.over = at.current.typed
      stopEditing(goBack)
      return drop(item, over)
    }
    keep()
    stopEditing(goBack)
  }
  return (
    <textarea
      autoFocus
      onFocus={(event) => event.target.select()}
      aria-label={t(`boards.canvas.words.${item.kind}`)}
      value={draft}
      maxLength={textMax(item.kind)}
      rows={hasLines(item.kind) ? undefined : 1}
      onChange={(event) => {
        at.current.typed = event.target.value
        setDraft(event.target.value)
      }}
      onBlur={() => finish(false)}
      onKeyDown={(event) => {
        event.stopPropagation()
        const done = event.key === 'Escape' || (event.key === 'Enter' && !hasLines(item.kind))
        if (!done || event.nativeEvent.isComposing) return
        event.preventDefault()
        finish(true)
      }}
      style={style}
      className={cn('nodrag nopan nowheel resize-none bg-transparent outline-none', className)}
    />
  )
}
