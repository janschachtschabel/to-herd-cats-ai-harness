import type { Editor } from '@tiptap/core'
import { act, fireEvent, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { FormulaForm } from './FormulaForm'
import { at, boundEditor, markdownOf, paragraph, text } from './testEditor.test-helper'
import { renderTools } from './tools.test-helper'

// KaTeX is still on its way: `answer` says when it is there.
let answer: (readable: boolean) => void
vi.mock('../../formula/render', () => ({
  showFormula: () => {},
  understood: () => new Promise<boolean>((resolve) => (answer = resolve)),
}))

let editor: Editor
const done = vi.fn()
beforeEach(async () => {
  done.mockClear()
  editor = await boundEditor(paragraph(text('Es gilt ')))
  at(editor, 'gilt ')
})
afterEach(() => editor.destroy())

async function typed() {
  const view = await renderTools(
    <FormulaForm editor={editor} readOnly={false} onDone={done} onCancel={() => {}} />,
  )
  const input = await screen.findByLabelText('Formel')
  fireEvent.change(input, { target: { value: 'x' } })
  return { view, enter: () => fireEvent.keyDown(input, { key: 'Enter' }) }
}

test('Enter pressed twice inserts the formula once', async () => {
  const { enter } = await typed()
  enter()
  const first = answer
  enter()
  await act(async () => (first(true), answer(true)))
  expect(markdownOf(editor)).toBe('Es gilt $`x`$')
  expect(done).toHaveBeenCalledOnce()
})

test('a dialog closed meanwhile inserts nothing', async () => {
  const { view, enter } = await typed()
  enter()
  view.unmount()
  await act(async () => answer(true))
  expect(markdownOf(editor)).toBe('Es gilt')
})

test('one that was refused can be corrected and sent again', async () => {
  const { enter } = await typed()
  enter()
  await act(async () => answer(false))
  expect(screen.getByText(/so nicht lesbar/)).toBeInTheDocument()
  enter()
  await act(async () => answer(true))
  expect(markdownOf(editor)).toBe('Es gilt $`x`$')
})
