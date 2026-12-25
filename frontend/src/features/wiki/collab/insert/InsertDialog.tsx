import type { Editor } from '@tiptap/react'
import { useState, type ReactNode } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { useDialogFocus } from '@/features/shared/dialogFocus'

/** The dialog of an insert tool. Closed by `done`, the focus goes to the text, to write
 *  on behind what was inserted; closed otherwise, back to the tool's button. */
export function InsertDialog({
  editor,
  title,
  description,
  open,
  busy = false,
  onOpenChange,
  children,
}: {
  editor: Editor
  title: string
  description: string
  open: boolean
  /** Something runs whose result the dialog shows: it cannot be closed meanwhile. */
  busy?: boolean
  onOpenChange: (open: boolean) => void
  children: (done: () => void) => ReactNode
}) {
  const [inserted, setInserted] = useState(false)
  const focus = useDialogFocus()
  const done = () => {
    setInserted(true)
    onOpenChange(false)
  }
  return (
    <Dialog open={open} onOpenChange={(next) => !busy && onOpenChange(next)}>
      <DialogContent
        className="sm:max-w-md"
        onOpenAutoFocus={focus.onOpenAutoFocus}
        onCloseAutoFocus={(event) => {
          if (!inserted || editor.isDestroyed) return focus.onCloseAutoFocus(event)
          setInserted(false)
          event.preventDefault()
          editor.view.focus()
        }}
      >
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>{description}</DialogDescription>
        </DialogHeader>
        {open && children(done)}
      </DialogContent>
    </Dialog>
  )
}
