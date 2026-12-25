import { useCallback, useInsertionEffect, useRef } from 'react'
import { lost, pageStart, returnFocus, usePageFocus } from './focus'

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

/** What every `DialogContent` does by itself (review D-9): the focus goes back to what
 *  had it when the dialog opened, else to the page's start. A dialog that places the
 *  focus on its own (`preventDefault` in its `onCloseAutoFocus`), and whatever took the
 *  focus on purpose meanwhile, keep it. */
export function useFocusBack() {
  const opener = useRef<HTMLElement | null>(null)
  const page = usePageFocus()
  const note = useCallback(() => {
    opener.current = openerNow()
  }, [])
  return {
    note,
    giveBack: (event: Event) => {
      if (event.defaultPrevented) return
      event.preventDefault()
      if (lost()) returnFocus(opener.current, () => pageStart(page?.current))
    },
  }
}

/** Notes the opener as the dialog's content enters the page: before `autoFocus` of a
 *  field in it moves the focus, which `onOpenAutoFocus` is then never told about. */
export function NoteOpener({ note }: { note: () => void }) {
  useInsertionEffect(note, [note])
  return null
}

/** The focused element; for an entry of a menu, which is gone once chosen, the button
 *  that opened the menu. */
function openerNow(): HTMLElement | null {
  const at = document.activeElement
  if (!(at instanceof HTMLElement) || at === document.body) return null
  const menu = at.closest('[role="menu"]')
  const button = menu && document.getElementById(menu.getAttribute('aria-labelledby') ?? '')
  return button ?? at
}
