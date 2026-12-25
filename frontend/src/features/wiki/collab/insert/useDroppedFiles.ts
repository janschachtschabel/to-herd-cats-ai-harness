import type { EditorView } from '@tiptap/pm/view'
import type { Editor } from '@tiptap/react'
import { useMemo, useRef, useState } from 'react'
import { personChanged, whileSignedIn } from '@/lib/signedIn'
import { useUploadAttachment } from '../../attachments/queries'
import { filesOf } from './droppedFiles'
import { insertAttachment, placeOf } from './media'
import type { Uploads } from './uploads'

/** Pictures and files pasted or dropped into the text: attached to the page one after
 *  the other, each then shown (or linked) where it was dropped. `uploads` tells the
 *  editor around the text what is still on its way. */
export function useDroppedFiles(pageId: string, uploads: Uploads) {
  const upload = useUploadAttachment(pageId).mutateAsync
  const editor = useRef<Editor | null>(null)
  const [uploading, setUploading] = useState<string | null>(null)
  const [error, setError] = useState<unknown>(null)
  const [left, setLeft] = useState(false)

  const handlers = useMemo(() => {
    function take(files: File[], pos: number): boolean {
      const target = editor.current
      if (files.length === 0 || !target?.isEditable) return false
      let place = placeOf(target, pos)
      const session = whileSignedIn() // of the one who put them there, for all of them
      setError(null)
      setLeft(false)
      files.forEach((file, index) =>
        uploads.add(async () => {
          setUploading(file.name)
          try {
            if (session.aborted) throw personChanged()
            const attachment = await upload(file)
            const end = insertAttachment(target, attachment, { at: place() ?? undefined })
            if (end === null) setLeft(true)
            else place = placeOf(target, end) // the next file stands behind this one
            return end !== null
          } catch (reason) {
            setError(reason)
            return false
          } finally {
            if (index === files.length - 1) setUploading(null)
          }
        }),
      )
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
  }, [upload, uploads])
  return { ...handlers, uploading, error, left }
}
