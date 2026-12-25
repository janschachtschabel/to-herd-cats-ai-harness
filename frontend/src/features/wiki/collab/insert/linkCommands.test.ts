import type { Editor } from '@tiptap/core'
import { afterEach, expect, test } from 'vitest'
import { makePage, nodeOf } from '@/test/api'
import { canLink, currentLink, setLink, wikiLink } from './linkCommands'
import { at, liveEditor, markdownOf, paragraph, text } from './testEditor.test-helper'

let editor: Editor | null = null
afterEach(() => {
  editor?.destroy()
  editor = null
})

test('selected text becomes a link; what is typed after it does not', () => {
  editor = liveEditor(paragraph(text('Siehe Handbuch bitte')))
  at(editor, 'Handbuch', true)
  setLink(editor, 'https://example.org', 'egal')
  expect(markdownOf(editor)).toBe('Siehe [Handbuch](https://example.org) bitte')
  editor.view.dispatch(editor.state.tr.insertText('!'))
  expect(markdownOf(editor)).toBe('Siehe [Handbuch](https://example.org)! bitte')
})

test('without a selection the label is inserted as the link', () => {
  editor = liveEditor(paragraph(text('Siehe ')))
  at(editor, 'Siehe ')
  setLink(editor, 'https://example.org/a', 'Beispiel')
  expect(markdownOf(editor)).toBe('Siehe [Beispiel](https://example.org/a)')
})

test('a link at the caret gets the new address and keeps its text', () => {
  editor = liveEditor(paragraph(text('Siehe Handbuch bitte')))
  at(editor, 'Handbuch', true)
  setLink(editor, 'https://alt.example', '')
  at(editor, 'Handb')
  expect(currentLink(editor)).toBe('https://alt.example')
  setLink(editor, 'https://neu.example', '')
  expect(markdownOf(editor)).toBe('Siehe [Handbuch](https://neu.example) bitte')
})

test('a title is linked as [[Titel]] only where that names this page alone', () => {
  const node = (title: string) => nodeOf(makePage({ title }))
  const start = node('Start')
  expect(wikiLink(start, [start, node('Urlaub')])).toBe('[[Start]]')
  expect(wikiLink(start, [start, node('start')])).toBeNull()
  const odd = node('Liste [alt]')
  expect(wikiLink(odd, [odd])).toBeNull()
  const code = node('Der `Code` und *Stern*')
  const link = wikiLink(code, [code])
  if (link !== null) {
    editor = liveEditor(paragraph(text(link)))
    expect(markdownOf(editor)).toBe(link)
  }
})

test('a title with two spaces in a row is linked by its address: [[…]] would not find it', () => {
  const twice = nodeOf(makePage({ title: 'Plan  2027' }))
  expect(wikiLink(twice, [twice])).toBeNull()
})

test('a picture takes no link: alone there is nothing to link, amid text it stays without', () => {
  const picture = { type: 'image', attrs: { src: '/x.png', alt: 'y' } }
  editor = liveEditor(paragraph(text('a '), picture, text(' b')))
  editor.commands.setNodeSelection(3)
  expect(canLink(editor)).toBe(false)
  editor.commands.setTextSelection({ from: 1, to: 6 })
  expect(canLink(editor)).toBe(true)
  setLink(editor, 'https://example.org', '')
  expect(editor.getHTML()).not.toMatch(/<a [^>]*>\s*<img/)
  expect(markdownOf(editor)).toContain('![y](/x.png)')
})
