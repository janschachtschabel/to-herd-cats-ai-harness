import { createContext, useContext, type RefObject } from 'react'

/** The page's heading to fall back on when what opened a dialog is gone once it
 *  closes (R17-6, G4-2): a page may name its own (the calendar's period, „Verbundene
 *  Kalender“, the conflicts); else the first heading of the page's main region. */
export const PageFocus = createContext<RefObject<HTMLElement | null> | null>(null)

export function usePageFocus(): RefObject<HTMLElement | null> | null {
  return useContext(PageFocus)
}

/** How long after a dialog closed its opener may still vanish (a list refetched
 *  after a deletion) and the focus be moved on from it. */
export const WATCH_MS = 10_000

/** The page's heading (focusable, `tabIndex=-1`) or its main region. */
export function pageStart(named?: HTMLElement | null): HTMLElement | null {
  if (named?.isConnected) return named
  const heading = document.querySelector<HTMLElement>('main h1')
  if (heading) {
    if (!heading.hasAttribute('tabindex')) heading.tabIndex = -1
    return heading
  }
  return document.querySelector<HTMLElement>('main')
}

export function lost(): boolean {
  const at = document.activeElement
  return at === null || at === document.body
}

/**
 * Gives the focus back to `opener` once a dialog closed (WCAG 2.4.3), or, where it is
 * gone with what the dialog deleted, to the page's start. The opener often leaves only
 * after the dialog closed (the list is read again), so for a while the focus follows
 * it there too, unless it has moved somewhere else meanwhile. The fallback never
 * scrolls the page (re-check RC-G2).
 */
export function returnFocus(opener: HTMLElement | null, fallback: () => HTMLElement | null) {
  if (!opener?.isConnected) {
    fallback()?.focus({ preventScroll: true })
    return
  }
  opener.focus()
  const observer = new MutationObserver(() => {
    if (opener.isConnected) return
    stop()
    if (lost()) fallback()?.focus({ preventScroll: true })
  })
  const moved = (event: FocusEvent) => {
    if (event.target !== opener) stop()
  }
  const timer = window.setTimeout(() => stop(), WATCH_MS)
  function stop() {
    observer.disconnect()
    document.removeEventListener('focusin', moved)
    window.clearTimeout(timer)
  }
  observer.observe(document.body, { childList: true, subtree: true })
  document.addEventListener('focusin', moved)
}
