import type { Editor, JSONContent } from '@tiptap/core'
import { NodeSelection, TextSelection } from '@tiptap/pm/state'
import { afterEach, expect, test } from 'vitest'
import { formulaBeside, selectedFormula, setFormula } from './formulaCommands'
import { insertTable } from './tableCommands'
import { at, boundEditor, markdownOf, paragraph, text } from './testEditor.test-helper'

let editor: Editor
afterEach(() => editor.destroy())

const code = (value: string): JSONContent => ({ ...text(value), marks: [{ type: 'code' }] })
const formula = (latex: string) => [text('$'), code(latex), text('$')]
const block = (latex: string): JSONContent => ({
  type: 'codeBlock',
  attrs: { language: 'math' },
  content: [text(latex)],
})
const type = (value: string) => editor.view.dispatch(editor.state.tr.insertText(value))
const inline = (latex: string) => setFormula(editor, { latex, block: false })
const ownLine = (latex: string) => setFormula(editor, { latex, block: true })

test('a formula goes in at the caret, and writing goes on behind it', async () => {
  editor = await boundEditor(paragraph(text('Es gilt immer')))
  at(editor, 'gilt ')
  expect(inline('x^2\n+ 1')).toBe(true)
  type(' und')
  expect(markdownOf(editor)).toBe('Es gilt $`x^2 + 1`$ undimmer')
})

test('it is as bold as the text it stands in, and never part of a link', async () => {
  const marks = [{ type: 'bold' }, { type: 'link', attrs: { href: 'https://a.de' } }]
  editor = await boundEditor(paragraph({ ...text('fett'), marks }))
  at(editor, 'fe')
  inline('x')
  expect(markdownOf(editor)).toBe('**[fe](https://a.de)$`x`$[tt](https://a.de)**')
  expect(selectedFormula(editor.state)).toBeNull()
  editor.view.dispatch(editor.state.tr.setSelection(formulaBeside(editor.state, -1)!))
  expect(selectedFormula(editor.state)).toMatchObject({ latex: 'x', block: false })
})

test('one on its own line goes below the paragraph, or in place of an empty one', async () => {
  editor = await boundEditor(paragraph(text('Oben')), paragraph(), paragraph(text('Unten')))
  at(editor, 'Ob')
  expect(ownLine('a\nb')).toBe(true)
  type('x')
  expect(markdownOf(editor)).toMatch(/^Oben\n\n```math\na\nb\n```\n\nx/)
  editor.commands.undo()
  editor.commands.undo()
  at(editor, 'Unten')
  ownLine('c')
  type('Ende')
  expect(markdownOf(editor)).toMatch(/Unten\n\n```math\nc\n```\n\nEnde$/)
})

test('a selected formula is changed, and moved between text and own line', async () => {
  editor = await boundEditor(paragraph(text('Es gilt '), ...formula('x'), text(' immer')))
  at(editor, 'x')
  inline('y')
  expect(markdownOf(editor)).toBe('Es gilt $`y`$ immer')
  at(editor, 'y')
  ownLine('z')
  expect(markdownOf(editor)).toBe('Es gilt immer\n\n```math\nz\n```')
  at(editor, 'z')
  expect(selectedFormula(editor.state)).toMatchObject({ latex: 'z', block: true })
  ownLine('w')
  at(editor, 'w')
  inline('v')
  type(' da')
  expect(markdownOf(editor)).toBe('Es gilt immer\n\n$`v`$ da')
})

test('in a table the formula stays in its cell; in code there is none', async () => {
  editor = await boundEditor(paragraph(text('Hier `')), {
    type: 'codeBlock',
    content: [text('code')],
  })
  at(editor, 'code')
  expect(inline('x')).toBe(false)
  expect(ownLine('x')).toBe(false)
  at(editor, 'Hier')
  insertTable(editor)
  inline('\\lvert x \\rvert | y')
  expect(markdownOf(editor)).toContain('| $`\\lvert x \\rvert \\| y`$ |')
  editor.setEditable(false)
  expect(inline('x')).toBe(false)
})

test('beside the caret: a formula in the text, or the one on the line before and after', async () => {
  editor = await boundEditor(block('a'), paragraph(...formula('x'), text(' b')), block('c'))
  const { state } = editor
  const caret = (pos: number) =>
    state.apply(state.tr.setSelection(TextSelection.create(state.doc, pos)))
  const start = caret(4)
  expect(formulaBeside(start, 1)).toMatchObject({ from: 4, to: 7 })
  expect(formulaBeside(start, -1)).toBeInstanceOf(NodeSelection)
  expect(formulaBeside(start, -1)).toMatchObject({ from: 0 })
  expect(formulaBeside(caret(7), -1)).toMatchObject({ from: 4, to: 7 })
  expect(formulaBeside(caret(8), -1)).toBeNull()
  expect(formulaBeside(caret(9), 1)).toMatchObject({ from: 10 })
})
