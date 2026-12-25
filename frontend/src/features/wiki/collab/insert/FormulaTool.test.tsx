import { Editor, getSchema } from '@tiptap/core'
import { prosemirrorJSONToYDoc } from '@tiptap/y-tiptap'
import { act, fireEvent, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { afterEach, expect, test, vi } from 'vitest'
import { FIELD, liveExtensions, markInput } from '@collab/editor.mjs'
import { markdownToJSON } from '@collab/markdown.mjs'
import { extensions } from '@collab/schema.mjs'
import { FormulaTool } from './FormulaTool'
import { FormulaView } from './formulaView'
import { at, markdownOf } from './testEditor.test-helper'
import { mount, renderTools } from './tools.test-helper'

let editor: Editor
afterEach(() => editor.destroy())
const pressed = vi.fn()

/** The live editor showing formulas, on a page with this Markdown. */
async function page(markdown: string) {
  const schema = getSchema(extensions())
  const document = prosemirrorJSONToYDoc(schema, markdownToJSON(markdown), FIELD)
  editor = new Editor({
    element: window.document.createElement('div'),
    extensions: [
      ...liveExtensions({ document }),
      FormulaView.configure({ hint: 'Formel ändern', onOpen: () => pressed() }),
    ],
  })
  mount(editor)
  await act(() => new Promise((resolve) => setTimeout(resolve, 5)))
  markInput(editor)
  return editor.view.dom
}

function Tool() {
  const [open, setOpen] = useState(false)
  pressed.mockImplementation(() => setOpen(true))
  return <FormulaTool editor={editor} disabled={false} open={open} onOpenChange={setOpen} />
}
const tool = () => screen.findByRole('button', { name: 'Formel einfügen oder ändern' })
const dialog = () => screen.getByRole('dialog')
const input = () => within(dialog()).getByLabelText('Formel')
const key = (name: string) => fireEvent.keyDown(editor.view.dom, { key: name, code: name })

test('the page shows formulas in place of their source, unless the caret is inside', async () => {
  const dom = await page('Es gilt $`x^2`$, 5 $ und 10 $\n\n```math\na\n```\n\nEnde')
  await waitFor(() => expect(dom.querySelectorAll('.formula-live math')).toHaveLength(2))
  expect(dom.querySelectorAll('p .formula-source')).toHaveLength(3)
  expect(dom.querySelector('pre')).toHaveClass('formula-source')
  act(() => at(editor, 'x'))
  expect(dom.querySelectorAll('p .formula-source')).toHaveLength(0)
  expect(dom.querySelectorAll('.formula-live')).toHaveLength(2)
  // Showing it changes nothing.
  expect(markdownOf(editor)).toBe('Es gilt $`x^2`$, 5 $ und 10 $\n\n```math\na\n```\n\nEnde')
})

test('beyond what a page may cost, the source stands in the editor too', async () => {
  const dom = await page(
    `Anfang\n\n${`\`\`\`math\n${'x'.repeat(4_900)}\n\`\`\`\n\n`.repeat(13)}$\`y\`$`,
  )
  expect(dom.querySelectorAll('.formula-live')).toHaveLength(12)
  expect(dom.querySelectorAll('pre:not(.formula-source)')).toHaveLength(1)
  expect(dom.querySelector('p code')).toBeVisible()
})

test('building blocks and a preview; what cannot be read is refused in words', async () => {
  await page('Es gilt ')
  renderTools(<Tool />)
  await userEvent.click(await tool())
  expect(dialog()).toHaveTextContent('Hier erscheint die Formel.')
  await userEvent.click(within(dialog()).getByRole('button', { name: 'Einfügen' }))
  expect(await screen.findByText('Bitte schreibe eine Formel.')).toBeInTheDocument()
  await userEvent.click(within(dialog()).getByRole('button', { name: 'Bruch' }))
  await waitFor(() => expect(input()).toHaveFocus())
  await userEvent.keyboard('1')
  expect(input()).toHaveValue('\\frac{1}{}')
  fireEvent.change(input(), { target: { value: '\\frac{1' } })
  await userEvent.click(within(dialog()).getByRole('button', { name: 'Einfügen' }))
  expect(await screen.findByText(/so nicht lesbar/)).toBeInTheDocument()
  fireEvent.change(input(), { target: { value: '\\frac{1}{2}' } })
  await userEvent.click(within(dialog()).getByLabelText('In einer eigenen Zeile'))
  await userEvent.click(within(dialog()).getByRole('button', { name: 'Einfügen' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  expect(markdownOf(editor)).toContain('```math\n\\frac{1}{2}\n```')
})

test('a press on a formula opens it for changing', async () => {
  const dom = await page('Es gilt $`x^2`$ immer\n\n```math\na\n```')
  renderTools(<Tool />)
  await tool()
  for (const [shown, latex] of [
    ['p .formula-live', 'x^2'],
    ['.formula-block', 'a'],
  ] as const) {
    const formula = dom.querySelector(shown)!
    fireEvent.mouseDown(formula, { button: 0 })
    fireEvent.mouseUp(dom.querySelector(shown)!)
    await screen.findByRole('dialog')
    expect(input()).toHaveValue(latex)
    fireEvent.change(input(), { target: { value: `${latex}+1` } })
    await userEvent.click(within(dialog()).getByRole('button', { name: 'Formel speichern' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  }
  expect(markdownOf(editor)).toBe('Es gilt $`x^2+1`$ immer\n\n```math\na+1\n```')
})

test('a read-only page opens nothing', async () => {
  const dom = await page('$`x`$')
  editor.setEditable(false)
  pressed.mockClear()
  fireEvent.mouseDown(dom.querySelector('.formula-live')!, { button: 0 })
  fireEvent.mouseUp(dom.querySelector('.formula-live')!)
  expect(pressed).not.toHaveBeenCalled()
})

test('the keyboard meets a formula as one thing', async () => {
  await page('ab$`x`$c\n\n```math\ny\n```\n\nEnde')
  at(editor, 'ab')
  editor.commands.setTextSelection(3)
  key('ArrowRight')
  expect(editor.state.selection).toMatchObject({ from: 3, to: 6 })
  key('ArrowRight')
  expect(editor.state.selection).toMatchObject({ from: 6, to: 6 })
  key('Backspace')
  expect(markdownOf(editor)).toMatch(/^abc\n/)
  at(editor, 'Ende')
  editor.commands.setTextSelection(editor.state.selection.from - 4)
  key('Backspace')
  key('Backspace')
  expect(markdownOf(editor)).toBe('abc\n\nEnde')
})
