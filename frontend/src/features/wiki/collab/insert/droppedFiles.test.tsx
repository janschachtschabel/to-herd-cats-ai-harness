import { act, renderHook, waitFor } from '@testing-library/react'
import type { Editor } from '@tiptap/core'
import type { EditorView } from '@tiptap/pm/view'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { afterEach, describe, expect, test } from 'vitest'
import { apiError, makeAttachment, mockApi } from '@/test/api'
import { filesOf } from './droppedFiles'
import { at, boundEditor, markdownOf, paragraph, text } from './testEditor.test-helper'
import { sendable } from './tools.test-helper'
import { Uploads } from './uploads'
import { useDroppedFiles } from './useDroppedFiles'

let editor: Editor | null = null
afterEach(() => {
  editor?.destroy()
  editor = null
})

const png = (name: string) => sendable(name, 'image/png')
/** jsdom has no DataTransfer. */
const transfer = (files: File[], data: Record<string, string> = {}) =>
  ({ files, getData: (type: string) => data[type] ?? '' }) as unknown as DataTransfer
const paste = (files: File[]) => ({ clipboardData: transfer(files) }) as unknown as ClipboardEvent

describe('what a paste is about', () => {
  test('a picture alone, or with the <img> it was copied from, is the picture', async () => {
    const file = await png('image.png')
    expect(filesOf(transfer([file]))).toEqual([file])
    expect(filesOf(transfer([file], { 'text/html': '<img src="https://x.example/a">' }))).toEqual([
      file,
    ])
  })

  test('a file copied in a file manager is the file, though its name comes as text', async () => {
    const [one, two] = [await png('Foto 1.png'), await png('b.png')]
    expect(filesOf(transfer([one], { 'text/plain': 'Foto 1.png' }))).toEqual([one])
    expect(filesOf(transfer([one, two], { 'text/plain': 'Foto 1.png\r\nb.png' }))).toEqual([
      one,
      two,
    ])
  })

  test('text that brings a picture of itself along stays text', async () => {
    const file = await png('image.png')
    expect(filesOf(transfer([file], { 'text/html': '<table><td>1</td></table>' }))).toEqual([])
    expect(filesOf(transfer([file], { 'text/plain': 'Wort' }))).toEqual([])
    expect(filesOf(null)).toEqual([])
  })
})

function hook(target: Editor) {
  const client = new QueryClient()
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={client}>{children}</QueryClientProvider>
  )
  const view = renderHook(() => useDroppedFiles('page-1', new Uploads()), { wrapper })
  view.result.current.attach(target)
  return view.result
}

describe('files pasted into the text', () => {
  test('are uploaded one after the other and stand in that order where they were pasted', async () => {
    let n = 0
    mockApi({
      'POST /api/pages/:id/attachments': () => {
        n += 1
        return {
          status: 201,
          body: makeAttachment({ id: `a${n}`, filename: `b${n}.png`, mime: 'image/png' }),
        }
      },
    })
    editor = await boundEditor(paragraph(text('eins')), paragraph(text('zwei')))
    at(editor, 'eins')
    const files = hook(editor)
    const pictures = [await png('b1.png'), await png('b2.png')]
    act(() => {
      const view = editor!.view as EditorView
      expect(files.current.handlePaste(view, paste(pictures))).toBe(true)
    })
    at(editor, 'zwei') // the person goes on elsewhere while it uploads
    await waitFor(() => expect(files.current.uploading).toBeNull())
    await waitFor(() =>
      expect(markdownOf(editor!)).toBe(
        'eins![b1](/api/attachments/a1?inline=1)![b2](/api/attachments/a2?inline=1)\n\nzwei',
      ),
    )
  })

  test('a refusal is told; one that arrives read-only is kept as an attachment only', async () => {
    let refuse = true
    mockApi({
      'POST /api/pages/:id/attachments': () =>
        refuse
          ? apiError(413, 'attachment.too_large')
          : { status: 201, body: makeAttachment({ id: 'a1' }) },
    })
    editor = await boundEditor(paragraph(text('eins')))
    const files = hook(editor)
    const picture = await png('a.png')
    act(() => void files.current.handlePaste(editor!.view, paste([picture])))
    await waitFor(() => expect(files.current.error).toBeTruthy())
    refuse = false
    act(() => void files.current.handlePaste(editor!.view, paste([picture])))
    editor.setEditable(false)
    await waitFor(() => expect(files.current.left).toBe(true))
    expect(files.current.error).toBeNull()
    expect(markdownOf(editor)).toBe('eins')
    expect(files.current.handlePaste(editor.view, paste([picture]))).toBe(false)
  })
})
