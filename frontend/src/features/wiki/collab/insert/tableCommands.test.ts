import type { Editor, JSONContent } from '@tiptap/core'
import { afterEach, describe, expect, test } from 'vitest'
import { canEditTable, editTable, insertTable, type TableAction } from './tableCommands'
import { at, liveEditor, markdownOf, paragraph, text } from './testEditor.test-helper'

let editor: Editor
afterEach(() => editor.destroy())

const EMPTY = '|  |  |  |\n| --- | --- | --- |\n|  |  |  |\n|  |  |  |'

const table = (align: string | null, ...rows: string[][]): JSONContent => ({
  type: 'table',
  content: rows.map((cells, i) => ({
    type: 'tableRow',
    content: cells.map((value) => ({
      type: i === 0 ? 'tableHeader' : 'tableCell',
      attrs: { align },
      content: [{ type: 'tableParagraph', content: [text(value)] }],
    })),
  })),
})

describe('inserting a table', () => {
  test('in an empty paragraph it takes its place, with a line after it to write on', () => {
    editor = liveEditor(paragraph(text('vorher')), { type: 'paragraph' })
    editor.commands.setTextSelection(editor.state.doc.content.size - 1)
    expect(insertTable(editor)).toBe(true)
    expect(markdownOf(editor).trim()).toBe(`vorher\n\n${EMPTY}`)
    expect(editor.state.doc.lastChild!.type.name).toBe('paragraph')
    editor.commands.insertContent('Kopf') // the caret stands in the first cell
    expect(markdownOf(editor)).toContain('| Kopf |  |  |')
  })

  test('in the middle of a sentence it stands below the paragraph, which stays whole', () => {
    editor = liveEditor(paragraph(text('ein ganzer Satz')), paragraph(text('danach')))
    at(editor, 'ganzer')
    insertTable(editor)
    expect(markdownOf(editor)).toBe(`ein ganzer Satz\n\n${EMPTY}\n\ndanach`)
  })

  test('in a list it stands after the list', () => {
    const item = (value: string) => ({ type: 'listItem', content: [paragraph(text(value))] })
    editor = liveEditor({ type: 'bulletList', content: [item('eins'), item('zwei')] })
    at(editor, 'eins')
    insertTable(editor)
    expect(markdownOf(editor).trim()).toBe(`- eins\n- zwei\n\n${EMPTY}`)
  })

  test('in a table there is none', () => {
    editor = liveEditor(table(null, ['a'], ['1']))
    at(editor, '1')
    expect(insertTable(editor)).toBe(false)
  })

  test('nothing is inserted once the text is read-only', () => {
    editor = liveEditor(paragraph(text('fest')))
    editor.setEditable(false)
    expect(insertTable(editor)).toBe(false)
    expect(markdownOf(editor)).toBe('fest')
  })
})

describe('changing a table', () => {
  test.each<[string, TableAction, string]>([
    ['1', 'rowBefore', '| a | b |\n| :-- | :-- |\n|  |  |\n| 1 | 2 |'],
    ['1', 'rowAfter', '| a | b |\n| :-- | :-- |\n| 1 | 2 |\n|  |  |'],
    ['a', 'rowBefore', '|  |  |\n| :-- | :-- |\n| a | b |\n| 1 | 2 |'],
    ['a', 'rowAfter', '| a | b |\n| :-- | :-- |\n|  |  |\n| 1 | 2 |'],
    ['a', 'deleteRow', '| 1 | 2 |\n| :-- | :-- |'],
    ['1', 'deleteRow', '| a | b |\n| :-- | :-- |'],
    ['1', 'columnBefore', '|  | a | b |\n| --- | :-- | :-- |\n|  | 1 | 2 |'],
    ['1', 'columnAfter', '| a |  | b |\n| :-- | --- | :-- |\n| 1 |  | 2 |'],
    ['1', 'deleteColumn', '| b |\n| :-- |\n| 2 |'],
  ])('at %s, %s keeps one header row and the alignment', (cell, action, expected) => {
    editor = liveEditor(table('left', ['a', 'b'], ['1', '2']))
    at(editor, cell)
    expect(editTable(editor, action)).toBe(true)
    const compact = markdownOf(editor).replace(/:-+/g, ':--')
    expect(compact.trim()).toBe(expected)
  })

  test('the last row and column stay; the table as a whole can go', () => {
    editor = liveEditor(paragraph(text('Text')), table(null, ['a']))
    at(editor, 'a')
    expect(canEditTable(editor, 'deleteRow')).toBe(false)
    expect(canEditTable(editor, 'deleteColumn')).toBe(false)
    expect(editTable(editor, 'deleteTable')).toBe(true)
    expect(markdownOf(editor).trim()).toBe('Text')
  })
})
