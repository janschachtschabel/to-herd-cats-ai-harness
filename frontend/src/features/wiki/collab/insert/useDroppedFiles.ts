import type { EditorView } from '@tiptap/pm/view'
import type { Editor } from '@tiptap/react'
import { useMemo, useRef, useState } from 'react'
import { useUploadAttachment } from '../../attachments/queries'
import { filesOf } from './droppedFiles'
import { insertAttachment, placeOf } from './media'

/** Pictures and files pasted or dropped into the text: attached to the page one after
 *  the other, each then shown (or linked) where it was dropped. */
export function useDroppedFiles(pageId: string) {
  const upload = useUploadAttachment(pageId).mutateAsync
  const editor = useRef<Editor | null>(null)
  const [uploading, setUploading] = useState<string | null>(null)
  const [error, setError] = useState<unknown>(null)
  const [left, setLeft] = useState(false)
  const queue = useRef<Promise<void>>(Promise.resolve())

  const handlers = useMemo(() => {
    function take(files: File[], pos: number): boolean {
      const target = editor.current
      if (files.length === 0 || !target?.isEditable) return false
      let place = placeOf(target, pos)
      setError(null)
      setLeft(false)
      queue.current = files.reduce(
        (before, file) =>
          before.then(async () => {
            setUploading(file.name)
            try {
              const attachment = await upload(file)
              const end = insertAttachment(target, attachment, { at: place() ?? undefined })
              if (end === null) setLeft(true)
              else place = placeOf(target, end) // the next file stands behind this one
            } catch (reason) {
              setError(reason)
            }
          }),
        queue.current,
      )
      queue.current = queue.current.then(() => setUploading(null))
      return true
    }
    return {
      /** `ref` of the editor the files go to. */
      attach: (next: Editor | null) => void (editor.current = next),
      handlePaste: (view: EditorView, event: ClipboardEvent) =>
        take(filesOf(event.clipboardData), view.state.selection.to),
      handleDrop: (view: EditorView, event: DragEvent, _slice: unknown, moved: boolean) => {
        if (moved) return false
        const at = view.posAtCoords({ left: event.clientX, top: event.clientY })
        const taken = take(filesOf(event.dataTransfer), at?.pos ?? view.state.selection.to)
        if (taken) event.preventDefault()
        return taken
      },
    }
  }, [upload])
  return { ...handlers, uploading, error, left }
}
