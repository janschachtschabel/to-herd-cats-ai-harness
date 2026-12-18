import { useRef } from 'react'
import { pageStart, returnFocus, usePageFocus } from './focus'

/** The two handlers a dialog opened from state passes to its `DialogContent`: the
 *  element that had the focus is noted when it opens and gets it back when it closes,
 *  else the page's start (`returnFocus`, WCAG 2.4.3; as `ConfirmDialog`). */
export function useDialogFocus() {
  const opener = useRef<HTMLElement | null>(null)
  const page = usePageFocus()
  return {
    onOpenAutoFocus: () => {
      const at = document.activeElement
      opener.current = at instanceof HTMLElement && at !== document.body ? at : null
    },
    onCloseAutoFocus: (event: Event) => {
      event.preventDefault()
      const target = opener.current
      opener.current = null
      returnFocus(target, () => pageStart(page?.current))
    },
  }
}
