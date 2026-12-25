import type {} from '@tiptap/extension-image'
import type { Editor, JSONContent } from '@tiptap/react'
import {
  absolutePositionToRelativePosition,
  relativePositionToAbsolutePosition,
  ySyncPluginKey,
} from '@tiptap/y-tiptap'
import { markInput } from '@collab/editor.mjs'
import type { Attachment } from '@/lib/api'
import { imageSource, isImage } from '../../attachments/markdown'

/** A file's name without its ending, as the first proposal for a picture's description. */
export const nameWithoutEnding = (filename: string) => filename.replace(/\.[^.]+$/, '')

/** A place in the text that stays where it is while others (or the person) write on:
 *  an upload takes a moment, and its picture belongs where it was dropped. */
export function placeOf(editor: Editor, pos: number): () => number | null {
  const sync = ySyncPluginKey.getState(editor.state)
  if (!sync?.binding) return () => null
  const place = absolutePositionToRelativePosition(pos, sync.type, sync.binding.mapping)
  return () => relativePositionToAbsolutePosition(sync.doc, sync.type, place, sync.binding!.mapping)
}

/** Shows the attachment (an image) or links it by its name (any other file) at `at`, or
 *  behind the selection, which stays. The position behind it, or null once the text is
 *  read-only. */
export function insertAttachment(
  editor: Editor,
  attachment: Attachment,
  { alt, at }: { alt?: string; at?: number } = {},
): number | null {
  if (editor.isDestroyed || !editor.isEditable) return null
  markInput(editor)
  const description = alt?.trim() || nameWithoutEnding(attachment.filename)
  const node: JSONContent = isImage(attachment)
    ? { type: 'image', attrs: { src: imageSource(attachment), alt: description } }
    : {
        type: 'text',
        text: attachment.filename,
        marks: [{ type: 'link', attrs: { href: attachment.url } }],
      }
  const { doc, selection } = editor.state
  const $at = doc.resolve(Math.min(at ?? selection.to, doc.content.size))
  // Beside a divider or in a code block there is no line that takes it: a new paragraph.
  const inline = $at.parent.inlineContent && $at.parent.type.name !== 'codeBlock'
  const pos = inline || $at.depth === 0 ? $at.pos : $at.after(1)
  const chain = editor.chain()
  if (at === undefined) chain.focus()
  const size = node.type === 'text' ? attachment.filename.length : 1
  const inserted = chain
    .insertContentAt(pos, inline ? node : { type: 'paragraph', content: [node] }, {
      updateSelection: at === undefined,
    })
    .command(({ tr }) => {
      tr.setStoredMarks([])
      return true
    })
    .run()
  return inserted ? pos + (inline ? 0 : 1) + size : null
}
