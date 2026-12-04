import { createContext, useCallback, useContext, useRef, type RefObject } from 'react'

/** The page's heading to fall back on when what opened a dialog is gone once it
 *  closes (R17-6): the calendar's period, „Verbundene Kalender“, the conflicts. */
export const PageFocus = createContext<RefObject<HTMLElement | null> | null>(null)

export function usePageFocus(): RefObject<HTMLElement | null> | null {
  return useContext(PageFocus)
}

/** Where the focus goes when a dialog opened from state closes (review M10a-C-2,
 *  WCAG 2.4.3): such a dialog has no Radix trigger, so Radix would leave it on the
 *  document. `remember` notes the focused element as it opens; `onCloseAutoFocus`
 *  (for `DialogContent`) gives it back, or, where it is gone (the event moved or was
 *  deleted), to `fallback` (the period's heading). */
export function useReturnFocus(fallback: RefObject<HTMLElement | null>) {
  const origin = useRef<HTMLElement | null>(null)
  const remember = useCallback(() => {
    const at = document.activeElement
    origin.current = at instanceof HTMLElement && at !== document.body ? at : null
  }, [])
  const onCloseAutoFocus = useCallback(
    (event: Event) => {
      event.preventDefault()
      const target = origin.current
      origin.current = null
      if (target?.isConnected) target.focus()
      else fallback.current?.focus()
    },
    [fallback],
  )
  return { remember, onCloseAutoFocus }
}
