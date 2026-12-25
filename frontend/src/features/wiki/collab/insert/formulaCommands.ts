// Formulas in the visual editor. The document holds only what Markdown writes (text, code,
// a code block, `formula/find.ts`), so every client and the collab process understand it;
// `formulaView.ts` shows it as a formula. A formula is handled as one thing: selected as a
// whole, changed in the dialog, deleted at once.
import type { Editor } from '@tiptap/react'
import type { Node } from '@tiptap/pm/model'
import { NodeSelection, TextSelection, type EditorState, type Selection } from '@tiptap/pm/state'
import { markInput } from '@collab/editor.mjs'
import { FORMULA_BLOCK, formulasIn, type Piece } from '../../formula/find'
import { insertBlock } from './insertBlock'

export interface Range {
  from: number
  to: number
}
export interface FormulaRange extends Range {
  latex: string
}

const CODE = 'code'

function pieceOf(node: Node): Piece {
  if (!node.isText) return null
  const others = node.marks.filter((mark) => mark.type.name !== CODE)
  return {
    text: node.text!,
    code: others.length < node.marks.length,
    marks: JSON.stringify(others.map((mark) => mark.toJSON())),
  }
}

const memo = new WeakMap<Node, FormulaRange[]>()

/** The formulas in a text block, from its content's start. Remembered per node: a
 *  document's nodes stay the same until they are changed. */
export function formulasInBlock(block: Node): FormulaRange[] {
  const known = memo.get(block)
  if (known) return known
  const starts: number[] = []
  block.forEach((_child, offset) => starts.push(offset))
  const pieces = block.children.map(pieceOf)
  const found = formulasIn(pieces).map((index) => ({
    from: starts[index]! - 1,
    to: starts[index + 1]! + 1,
    latex: pieces[index]!.text,
  }))
  memo.set(block, found)
  return found
}

export const isFormulaBlock = (node: Node | null | undefined): node is Node =>
  node?.type.name === 'codeBlock' &&
  node.attrs.language === FORMULA_BLOCK &&
  node.textContent.trim() !== ''

/** The formulas in the text block the position is in. */
function around(state: EditorState, pos: number): FormulaRange[] {
  const $pos = state.doc.resolve(pos)
  if (!$pos.parent.isTextblock) return []
  const start = $pos.start()
  return formulasInBlock($pos.parent).map(({ from, to, latex }) => ({
    from: start + from,
    to: start + to,
    latex,
  }))
}

export interface Selected {
  latex: string
  block: boolean
}

/** The formula that is selected or that the caret is in. */
export function selectedFormula(state: EditorState): (FormulaRange & Selected) | null {
  const { selection } = state
  const { $from, from, to } = selection
  if (selection instanceof NodeSelection) {
    if (!isFormulaBlock(selection.node)) return null
    return { from, to, latex: selection.node.textContent, block: true }
  }
  if (isFormulaBlock($from.parent) && $from.sameParent(selection.$to)) {
    return { from: $from.before(), to: $from.after(), latex: $from.parent.textContent, block: true }
  }
  const inline = around(state, from).find(
    (range) =>
      (range.from === from && range.to === to) ||
      (range.from < from && to < range.to) ||
      (from !== to && range.from <= from && to <= range.to),
  )
  return inline ? { ...inline, block: false } : null
}

/** The selection holding the whole formula that ends (`-1`) or starts (`1`) at the caret:
 *  one in the text, or the formula on the line before or after this one. */
export function formulaBeside(state: EditorState, side: -1 | 1): Selection | null {
  const { $from, empty, from } = state.selection
  if (!empty || !$from.parent.isTextblock) return null
  const inline = around(state, from).find((range) => (side < 0 ? range.to : range.from) === from)
  if (inline) return TextSelection.create(state.doc, inline.from, inline.to)
  if ($from.depth === 0) return null
  if ($from.parentOffset !== (side < 0 ? 0 : $from.parent.content.size)) return null
  const edge = side < 0 ? $from.before() : $from.after()
  const $edge = state.doc.resolve(edge)
  const next = side < 0 ? $edge.nodeBefore : $edge.nodeAfter
  if (!isFormulaBlock(next)) return null
  return NodeSelection.create(state.doc, side < 0 ? edge - next.nodeSize : edge)
}

/** Whether a formula may stand at the selection: not inside code. */
export function canInsertFormula(editor: Editor): boolean {
  if (selectedFormula(editor.state)) return true
  return !editor.isActive('codeBlock') && !editor.isActive(CODE)
}

/** Whether the caret is where only a line of text fits (a table's cell): no formula on a
 *  line of its own there. */
export const inlineOnly = (editor: Editor) =>
  editor.isActive('table') && !selectedFormula(editor.state)?.block

/** Writes the formula in place of the selected one, or at the caret; false once the text
 *  is read-only. */
export function setFormula(editor: Editor, { latex, block }: Selected): boolean {
  const { state } = editor
  const { schema } = state
  const old = selectedFormula(state)
  if (!editor.isEditable || (!old && !canInsertFormula(editor))) return false
  markInput(editor)
  if (block) {
    const node = schema.nodes.codeBlock!.create({ language: FORMULA_BLOCK }, schema.text(latex))
    if (old?.block) {
      const tr = state.tr.replaceWith(old.from, old.to, node)
      const after = TextSelection.findFrom(tr.doc.resolve(old.from + node.nodeSize), 1, true)
      editor.view.dispatch(after ? tr.setSelection(after) : tr)
      return true
    }
    return insertBlock(editor, [node], { behind: true, instead: old })
  }
  const { from, to } = old ?? state.selection
  const $from = state.doc.resolve(from)
  const marks = (state.storedMarks ?? $from.marks()).filter(
    (mark) => mark.type.name !== CODE && mark.type.name !== 'link',
  )
  // A line break is a space to the page view.
  const code = schema.text(latex.replace(/\s*\n\s*/g, ' '), [...marks, schema.marks.code!.create()])
  const nodes = [schema.text('$', marks), code, schema.text('$', marks)]
  const size = code.nodeSize + 2
  const tr = old?.block
    ? state.tr.replaceWith(from, to, schema.nodes.paragraph!.create(null, nodes))
    : state.tr.replaceWith(from, to, nodes)
  const end = from + size + (old?.block ? 1 : 0)
  tr.setSelection(TextSelection.create(tr.doc, end)).setStoredMarks(marks)
  editor.view.dispatch(tr.scrollIntoView())
  return true
}
