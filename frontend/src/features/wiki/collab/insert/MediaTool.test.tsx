import type { Editor } from '@tiptap/core'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test } from 'vitest'
import { apiError, makeAttachment, mockApi, page } from '@/test/api'
import { MediaTool } from './MediaTool'
import type { MediaKind } from './MediaForm'
import { at, boundEditor, markdownOf, paragraph, text } from './testEditor.test-helper'
import { choose, renderTools, sendable } from './tools.test-helper'

let editor: Editor
afterEach(() => editor.destroy())

const picture = makeAttachment({ id: 'p1', filename: 'Logo.png', mime: 'image/png' })
const pdf = makeAttachment({ id: 'f1', filename: 'Plan.pdf', mime: 'application/pdf' })
const LIST = 'GET /api/pages/:id/attachments'
const POST = 'POST /api/pages/:id/attachments'

async function open(kind: MediaKind, routes: Record<string, unknown>) {
  const api = mockApi({ [LIST]: page([picture, pdf]), ...routes })
  editor = await boundEditor(paragraph(text('Hier: ')))
  at(editor, 'Hier: ')
  renderTools(<MediaTool kind={kind} editor={editor} disabled={false} pageId="page-1" />)
  const name = kind === 'image' ? 'Bild einfügen' : 'Datei einfügen'
  await userEvent.click(await screen.findByRole('button', { name }))
  return api
}

const photo = () => sendable('Team Foto.png', 'image/png')

test('an image from the computer is uploaded and shown with its description', async () => {
  const made = makeAttachment({ id: 'n1', filename: 'Team Foto.png', mime: 'image/png' })
  const api = await open('image', { [POST]: { status: 201, body: made } })
  await userEvent.click(screen.getByRole('button', { name: 'Einfügen' }))
  expect(screen.getByRole('alert')).toHaveTextContent('Bitte wähle eine Datei aus.')
  choose(screen.getByLabelText(/^Bild vom Computer/, { selector: 'input' }), await photo())
  expect(screen.getByText('Ausgewählt: Team Foto.png')).toBeInTheDocument()
  const alt = screen.getByLabelText('Beschreibung des Bildes')
  expect(alt).toHaveValue('Team Foto')
  await userEvent.clear(alt)
  await userEvent.type(alt, 'Wir im Sommer')
  await userEvent.click(screen.getByRole('button', { name: 'Einfügen' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  expect(api.find('POST', '/api/pages/page-1/attachments')).toHaveLength(1)
  expect(markdownOf(editor)).toBe('Hier: ![Wir im Sommer](/api/attachments/n1?inline=1)')
})

test('a file the page has already is linked without an upload', async () => {
  const api = await open('file', {})
  const existing = await screen.findByLabelText('Oder eine Datei dieser Seite')
  expect(existing).not.toHaveTextContent('Logo.png')
  await userEvent.selectOptions(existing, 'f1')
  await userEvent.click(screen.getByRole('button', { name: 'Einfügen' }))
  expect(markdownOf(editor)).toBe('Hier: [Plan.pdf](/api/attachments/f1)')
  expect(api.find('POST', '/api/pages/page-1/attachments')).toHaveLength(0)
})

test('a refused upload says why, inserts nothing and keeps the dialog', async () => {
  await open('image', { [POST]: apiError(413, 'attachment.too_large') })
  choose(screen.getByLabelText(/^Bild vom Computer/, { selector: 'input' }), await photo())
  await userEvent.click(screen.getByRole('button', { name: 'Einfügen' }))
  expect(await screen.findByText(/zu groß/)).toBeInTheDocument()
  expect(screen.getByRole('dialog')).toBeInTheDocument()
  expect(markdownOf(editor)).toBe('Hier:')
})
