import type { Editor } from '@tiptap/core'
import { afterEach, expect, test } from 'vitest'
import { makeAttachment } from '@/test/api'
import { insertAttachment, placeOf } from './media'
import { at, boundEditor, liveEditor, markdownOf, paragraph, text } from './testEditor.test-helper'

let editor: Editor
afterEach(() => editor.destroy())

const picture = makeAttachment({ id: 'p1', filename: 'Logo neu.png', mime: 'image/png' })
const file = makeAttachment({ id: 'f1', filename: 'Plan [2].pdf' })

test('an image stands at the caret, described by what was typed, else by its name', () => {
  editor = liveEditor(paragraph(text('Bild: ')))
  at(editor, 'Bild: ')
  insertAttachment(editor, picture, { alt: ' Das Logo ' })
  insertAttachment(editor, picture)
  expect(markdownOf(editor)).toBe(
    'Bild: ![Das Logo](/api/attachments/p1?inline=1)![Logo neu](/api/attachments/p1?inline=1)',
  )
})

test('another file is a link by its name; a selection stays and typing goes on beside it', () => {
  editor = liveEditor(paragraph(text('Siehe hier')))
  at(editor, 'hier', true)
  insertAttachment(editor, file)
  editor.view.dispatch(editor.state.tr.insertText('.'))
  expect(markdownOf(editor)).toBe('Siehe hier[Plan \\[2\\].pdf](/api/attachments/f1).')
})

test('from a code block it goes below', () => {
  editor = liveEditor({ type: 'codeBlock', content: [text('x = 1')] })
  at(editor, 'x')
  insertAttachment(editor, picture)
  expect(markdownOf(editor)).toBe('```\nx = 1\n```\n\n![Logo neu](/api/attachments/p1?inline=1)')
})

test('a read-only or closed editor takes nothing', () => {
  editor = liveEditor(paragraph(text('fest')))
  editor.setEditable(false)
  expect(insertAttachment(editor, picture)).toBeNull()
  expect(markdownOf(editor)).toBe('fest')
  editor.destroy()
  expect(insertAttachment(editor, picture)).toBeNull()
})

test('a place holds while the text around it changes; the caret stays where it is', async () => {
  editor = await boundEditor(paragraph(text('eins zwei')), paragraph(text('drei')))
  at(editor, 'eins')
  const place = placeOf(editor, editor.state.selection.to)
  editor.view.dispatch(editor.state.tr.insertText('ganz neu ', 1))
  at(editor, 'drei')
  const end = insertAttachment(editor, picture, { at: place()! })
  insertAttachment(editor, file, { at: end! })
  editor.view.dispatch(editor.state.tr.insertText('!'))
  expect(markdownOf(editor)).toBe(
    'ganz neu eins![Logo neu](/api/attachments/p1?inline=1)' +
      '[Plan \\[2\\].pdf](/api/attachments/f1) zwei\n\ndrei!',
  )
})
