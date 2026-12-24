import { useEffect, useRef, useState, type ComponentPropsWithoutRef } from 'react'

type Shown<T extends 'pre' | 'table'> = ComponentPropsWithoutRef<T> & { node?: unknown }

/** `tabIndex` 0 while the element is wider inside than outside, so whoever has no
 *  pointer can scroll it (WCAG 2.1.1; audit 5, AU5-11); no tab stop otherwise. */
function useKeyboardScroll<T extends HTMLElement>(children: unknown) {
  const box = useRef<T>(null)
  const [wide, setWide] = useState(false)
  useEffect(() => {
    const element = box.current
    if (!element) return
    const look = () => setWide(element.scrollWidth > element.clientWidth)
    look()
    const observer = new ResizeObserver(look)
    observer.observe(element)
    return () => observer.disconnect()
  }, [children])
  return { ref: box, tabIndex: wide ? 0 : undefined }
}

/** A code block of rendered Markdown (react-markdown's `pre`). */
export function ScrollablePre({ node: _node, ...props }: Shown<'pre'>) {
  return <pre {...props} {...useKeyboardScroll<HTMLPreElement>(props.children)} />
}

/** A table of rendered Markdown (react-markdown's `table`). */
export function ScrollableTable({ node: _node, ...props }: Shown<'table'>) {
  return <table {...props} {...useKeyboardScroll<HTMLTableElement>(props.children)} />
}
