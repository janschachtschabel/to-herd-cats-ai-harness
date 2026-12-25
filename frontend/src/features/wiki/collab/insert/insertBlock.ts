import type { Editor } from '@tiptap/react'
import type { Node } from '@tiptap/pm/model'
import { TextSelection } from '@tiptap/pm/state'
import { markInput } from '@collab/editor.mjs'

/** Inserts a block of its own (never inside a list or a quote, where Markdown could lose
 *  it): below the block the caret is in, or in place of an empty paragraph, with a
 *  paragraph after it to go on writing. The caret goes into the block, or `behind` it;
 *  `instead`: the text it takes the place of. */
export function insertBlock(
  editor: Editor,
  nodes: Node[],
  {
    behind = false,
    instead = null,
  }: { behind?: boolean; instead?: { from: number; to: number } | null } = {},
): boolean {
  markInput(editor)
  const { state } = editor
  const { tr } = state
  if (instead) tr.delete(instead.from, instead.to)
  const $to = tr.doc.resolve(instead ? instead.from : state.selection.to)
  const block = $to.depth > 0 ? $to.node(1) : null
  const replaces = block?.type.name === 'paragraph' && block.childCount === 0
  const end = block ? $to.after(1) : $to.pos
  const start = replaces ? $to.before(1) : end
  const last = end === tr.doc.content.size
  tr.replaceWith(start, end, last ? [...nodes, state.schema.nodes.paragraph!.create()] : nodes)
  const size = nodes.reduce((sum, node) => sum + node.nodeSize, 0)
  tr.setSelection(TextSelection.near(tr.doc.resolve(start + (behind ? size : 1)))).scrollIntoView()
  editor.view.dispatch(tr)
  editor.view.focus()
  return true
}
