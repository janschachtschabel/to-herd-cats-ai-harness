// Tables from the toolbar. Markdown's tables have exactly one header row, the first
// (GFM), so whatever a command leaves is brought back to that; a table inserted here is
// a block of its own, never inside a list or a quote, where Markdown would lose it.
import { findParentNode, type Editor } from '@tiptap/react'
import type {} from '@tiptap/extension-table'
import { TextSelection, type Transaction } from '@tiptap/pm/state'
import { markInput } from '@collab/editor.mjs'

const ROWS = 3
const COLUMNS = 3

const inTable = findParentNode((node) => node.type.name === 'table')

/** Inserts an empty table (one header row, two rows) below the block the caret is in,
 *  or in place of an empty paragraph, with a paragraph after it to go on writing. */
export function insertTable(editor: Editor): boolean {
  const { state } = editor
  if (!editor.isEditable || inTable(state.selection)) return false
  markInput(editor)
  const { nodes } = state.schema
  const row = (type: string) =>
    nodes.tableRow!.create(
      null,
      Array.from({ length: COLUMNS }, () => nodes[type]!.createAndFill()!),
    )
  const table = nodes.table!.create(null, [
    row('tableHeader'),
    ...Array.from({ length: ROWS - 1 }, () => row('tableCell')),
  ])
  const { $to } = state.selection
  const block = $to.depth > 0 ? $to.node(1) : null
  const replaces = block?.type.name === 'paragraph' && block.childCount === 0
  const end = block ? $to.after(1) : $to.pos
  const start = replaces ? $to.before(1) : end
  const last = end === state.doc.content.size
  const tr = state.tr.replaceWith(start, end, last ? [table, nodes.paragraph!.create()] : [table])
  tr.setSelection(TextSelection.near(tr.doc.resolve(start + 1))).scrollIntoView()
  editor.view.dispatch(tr)
  editor.view.focus()
  return true
}

export const TABLE_ACTIONS = {
  rowBefore: 'addRowBefore',
  rowAfter: 'addRowAfter',
  columnBefore: 'addColumnBefore',
  columnAfter: 'addColumnAfter',
  deleteRow: 'deleteRow',
  deleteColumn: 'deleteColumn',
  deleteTable: 'deleteTable',
} as const

export type TableAction = keyof typeof TABLE_ACTIONS

/** Whether the action applies at the caret (not the last row's or column's deletion). */
export function canEditTable(editor: Editor, action: TableAction): boolean {
  const table = inTable(editor.state.selection)?.node
  if (!table) return false
  if (action === 'deleteRow' && table.childCount < 2) return false
  if (action === 'deleteColumn' && table.firstChild!.childCount < 2) return false
  return editor.can()[TABLE_ACTIONS[action]]()
}

/** Adds or deletes a row or column at the caret, or the table. */
export function editTable(editor: Editor, action: TableAction): boolean {
  if (!editor.isEditable || !canEditTable(editor, action)) return false
  markInput(editor)
  return editor
    .chain()
    .focus()
    [TABLE_ACTIONS[action]]()
    .command(({ tr }) => {
      keepHeaderRow(tr)
      return true
    })
    .run()
}

/** The first row becomes the header row and the only one; a header row added above the
 *  old one takes its columns' alignment. */
function keepHeaderRow(tr: Transaction) {
  const found = inTable(tr.selection)
  if (!found) return
  const { tableHeader, tableCell } = tr.doc.type.schema.nodes
  const second = found.node.maybeChild(1)
  found.node.forEach((row, rowOffset, index) => {
    row.forEach((cell, cellOffset, column) => {
      const type = index === 0 ? tableHeader! : tableCell!
      const align =
        cell.attrs.align ?? (index === 0 ? second?.maybeChild(column)?.attrs.align : null) ?? null
      if (cell.type === type && cell.attrs.align === align) return
      // Same size: the positions of the cells after it stay.
      tr.setNodeMarkup(found.start + rowOffset + 1 + cellOffset, type, { ...cell.attrs, align })
    })
  })
}
