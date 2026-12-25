import type { Editor } from '@tiptap/core'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test } from 'vitest'
import { makePage, nodeOf } from '@/test/api'
import { LinkTool } from './LinkTool'
import { at, boundEditor, markdownOf, paragraph, text } from './testEditor.test-helper'
import { mount, renderTools } from './tools.test-helper'

let editor: Editor
afterEach(() => editor.destroy())

const start = nodeOf(makePage({ id: 'p-start', title: 'Start', path: 'start' }))
const twin = nodeOf(makePage({ id: 'p-a', title: 'Notizen', path: 'a' }))
const other = nodeOf(makePage({ id: 'p-b', title: 'Notizen', path: 'b' }))

async function open(disabled = false) {
  renderTools(<LinkTool editor={editor} disabled={disabled} />, [start, twin, other])
  await userEvent.click(await screen.findByRole('button', { name: 'Link einfügen oder ändern' }))
}

test('the selected text becomes a link; an address needs no https://', async () => {
  editor = mount(await boundEditor(paragraph(text('Siehe Handbuch'))))
  at(editor, 'Handbuch', true)
  await open()
  expect(screen.getByText('Der markierte Text wird zum Link.')).toBeInTheDocument()
  expect(screen.queryByLabelText('Text des Links (freiwillig)')).not.toBeInTheDocument()
  await userEvent.type(screen.getByLabelText('Adresse'), 'www.beispiel.de{Enter}')
  expect(markdownOf(editor)).toBe('Siehe [Handbuch](https://www.beispiel.de)')
  await waitFor(() => expect(editor.view.dom).toHaveFocus())
})

test('an address that is none is refused in words and changes nothing', async () => {
  editor = await boundEditor(paragraph(text('Siehe Handbuch')))
  at(editor, 'Handbuch', true)
  await open()
  await userEvent.type(screen.getByLabelText('Adresse'), 'javascript:alert(1){Enter}')
  expect(screen.getByText(/keine gültige Webadresse/)).toBeInTheDocument()
  expect(markdownOf(editor)).toBe('Siehe Handbuch')
})

test('a page is picked from a list: by its title, or by its address where that is not its own', async () => {
  editor = await boundEditor(paragraph(text('Siehe ')))
  at(editor, 'Siehe ')
  await open()
  await userEvent.click(screen.getByLabelText('Seite in diesem Wiki'))
  await userEvent.click(screen.getByRole('button', { name: 'Einfügen' }))
  expect(screen.getByText('Bitte wähle eine Seite.')).toBeInTheDocument()
  await userEvent.selectOptions(screen.getByLabelText('Seite'), 'p-start')
  await userEvent.click(screen.getByRole('button', { name: 'Einfügen' }))
  expect(markdownOf(editor)).toBe('Siehe [[Start]]')
  await userEvent.click(screen.getByRole('button', { name: 'Link einfügen oder ändern' }))
  await userEvent.click(screen.getByLabelText('Seite in diesem Wiki'))
  await userEvent.selectOptions(screen.getByLabelText('Seite'), 'p-b')
  await userEvent.click(screen.getByRole('button', { name: 'Einfügen' }))
  expect(markdownOf(editor)).toBe('Siehe [[Start]][Notizen](/go/page/p-b)')
})

test('a link at the caret shows its address and is changed', async () => {
  editor = await boundEditor(paragraph(text('Siehe Handbuch')))
  at(editor, 'Handbuch', true)
  editor.commands.setLink({ href: 'https://alt.example' })
  at(editor, 'Hand')
  await open()
  expect(screen.getByRole('heading', { name: 'Link ändern' })).toBeInTheDocument()
  const address = screen.getByLabelText('Adresse')
  expect(address).toHaveValue('https://alt.example')
  await userEvent.clear(address)
  await userEvent.type(address, 'anna@beispiel.de{Enter}')
  expect(markdownOf(editor)).toContain('[Handbuch](mailto:anna@beispiel.de)')
})

test('when the text turns read-only meanwhile nothing is inserted, and the dialog says so', async () => {
  editor = await boundEditor(paragraph(text('Siehe ')))
  const view = await renderTools(<LinkTool editor={editor} disabled={false} />)
  await userEvent.click(await screen.findByRole('button', { name: 'Link einfügen oder ändern' }))
  editor.setEditable(false)
  await userEvent.type(screen.getByLabelText('Adresse'), 'beispiel.de{Enter}')
  expect(markdownOf(editor)).toBe('Siehe')
  expect(screen.getByRole('dialog')).toBeInTheDocument()
  view.unmount()
})

test('a relative address nobody touched stays as it is', async () => {
  editor = await boundEditor(paragraph(text('Siehe Handbuch')))
  at(editor, 'Handbuch', true)
  editor.commands.setLink({ href: 'README.md' })
  at(editor, 'Hand')
  await open()
  await userEvent.click(screen.getByLabelText('Adresse'))
  await userEvent.keyboard('{Enter}')
  expect(markdownOf(editor)).toContain('[Handbuch](README.md)')
})
