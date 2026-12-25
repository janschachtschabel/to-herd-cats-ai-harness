// The live editor on a shared document, for the tests of the insert tools.
import { Editor, getSchema, type JSONContent } from '@tiptap/core'
import { prosemirrorJSONToYDoc } from '@tiptap/y-tiptap'
import { FIELD, liveExtensions, markInput } from '@collab/editor.mjs'
import { extensions } from '@collab/schema.mjs'
import { jsonToMarkdown } from '@collab/serialize.mjs'

export const text = (value: string): JSONContent => ({ type: 'text', text: value })
export const paragraph = (...content: JSONContent[]): JSONContent => ({
  type: 'paragraph',
  content,
})

export function liveEditor(...content: JSONContent[]): Editor {
  const document = prosemirrorJSONToYDoc(getSchema(extensions()), { type: 'doc', content }, FIELD)
  return new Editor({
    element: window.document.createElement('div'),
    extensions: liveExtensions({ document }),
  })
}

/** The editor binds to the document a moment after it is made (it draws it anew, which
 *  resets the caret); a test that waits for anything waits for that first. */
export async function boundEditor(...content: JSONContent[]): Promise<Editor> {
  const editor = liveEditor(...content)
  await new Promise((resolve) => setTimeout(resolve, 5))
  markInput(editor) // else the load guard drops what a test writes itself
  return editor
}

export const markdownOf = (editor: Editor) => jsonToMarkdown(editor.getJSON())

/** Puts the caret behind `value`, or selects it. */
export function at(editor: Editor, value: string, select = false) {
  let from = -1
  editor.state.doc.descendants((node, pos) => {
    if (node.isText && node.text!.includes(value)) from = pos + node.text!.indexOf(value)
  })
  const to = from + value.length
  editor.commands.setTextSelection(select ? { from, to } : to)
}
