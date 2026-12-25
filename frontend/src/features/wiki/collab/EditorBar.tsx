import { useEffect, useRef, type ReactNode } from 'react'
import { roomOf } from './barRoom'

/** The live editor's head and toolbar, always in sight: it sticks to the top of the page's
 *  scroller while the text scrolls below. `toolbarSlot` gets the element the editor puts
 *  its toolbar in (the editor is made anew with each document, the bar stays). */
export function EditorBar({
  children,
  toolbarSlot,
}: {
  children: ReactNode
  toolbarSlot: (element: HTMLElement | null) => void
}) {
  const bar = useRef<HTMLDivElement>(null)
  // The browser's own scrolling to the caret (arrow keys) keeps clear of the bar too. Only
  // while the text has the focus: the bar lies in that room itself, so with it each tool
  // focused there, also when its dialog closes, would scroll the text away in vain.
  useEffect(() => {
    const element = bar.current
    const scroller = element?.closest<HTMLElement>('main')
    if (!element || !scroller) return
    let writing = false
    const keepClear = () => {
      scroller.style.scrollPaddingTop = writing ? `${roomOf(element)}px` : ''
    }
    const moved = ({ type, target }: FocusEvent) => {
      writing = type === 'focusin' && target instanceof Element && target.matches('.ProseMirror')
      keepClear()
    }
    scroller.addEventListener('focusin', moved)
    scroller.addEventListener('focusout', moved)
    const observer = new ResizeObserver(keepClear)
    observer.observe(element)
    return () => {
      scroller.removeEventListener('focusin', moved)
      scroller.removeEventListener('focusout', moved)
      observer.disconnect()
      scroller.style.scrollPaddingTop = ''
    }
  }, [])
  return (
    <div
      ref={bar}
      data-editor-bar
      className="sticky top-0 z-10 -mx-1 flex flex-col gap-1 border-b bg-background px-1 pt-2 print:hidden"
    >
      {children}
      <div ref={toolbarSlot} />
    </div>
  )
}
