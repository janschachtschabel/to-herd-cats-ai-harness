import { useLayoutEffect, type RefObject } from 'react'

/** Below the board there stays this much of the page. */
const MARGIN = 24

/** Gives the board the rest of the window below where it begins, so its tools are in sight
 *  whatever stands above it (on a phone the space's header breaks into several lines). */
export function useRoomBelow(ref: RefObject<HTMLElement | null>) {
  useLayoutEffect(() => {
    const board = ref.current!
    const page = board.closest('main') // it scrolls, not the window
    const fit = () => {
      const top = board.getBoundingClientRect().top + (page?.scrollTop ?? 0)
      board.style.height = `calc(100dvh - ${Math.round(top) + MARGIN}px)`
    }
    fit()
    const above = new ResizeObserver(fit)
    above.observe(page?.firstElementChild ?? document.body)
    return () => above.disconnect()
  }, [ref])
}
