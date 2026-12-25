import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, renderHook, screen, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { beforeEach, describe, expect, test } from 'vitest'
import { meQuery } from '@/features/auth/queries'
import type { ApiError } from '@/lib/api'
import { noteSignedIn } from '@/lib/signedIn'
import { apiError, type Call, makeAttachment, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeFile } from '@/test/nodeFile'
import { renderApp } from '@/test/render'
import { boundEditor, paragraph, text } from '../collab/insert/testEditor.test-helper'
import { Uploads } from '../collab/insert/uploads'
import { useDroppedFiles } from '../collab/insert/useDroppedFiles'
import { useDrop } from '../files/dropping'
import { useUploadAttachment } from './queries'

const limited = { ...apiError(429, 'rate.limited'), headers: { 'Retry-After': '1' } }

/** Whose session the browser's cookie is, and under whose each file arrived. */
let who: string
let sent: string[]
beforeEach(() => {
  who = 'mia'
  sent = []
})

const api = (more: Parameters<typeof mockApi>[0] = {}) =>
  mockApi({
    ...more, // the first route that fits answers
    'GET /api/auth/me': () => makeMe([], { id: who }),
    'POST /api/pages/:id/attachments': (call: Call) => {
      sent.push(`${who}: ${call.query.get('filename')}`)
      return who === 'mia' ? limited : { status: 201, body: makeAttachment() }
    },
  })

function hook<T>(use: () => T) {
  const client = new QueryClient()
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={client}>{children}</QueryClientProvider>
  )
  return renderHook(use, { wrapper }).result
}

/** Longer than the wait `limited` asks for. */
const pastTheWait = () => act(() => new Promise((done) => setTimeout(done, 1500)))

async function dropTwoFiles() {
  const given = makeSpace({ id: 's-1', name: 'Vertrieb', my_role: 'editor' })
  api({
    'GET /api/spaces': page([given]),
    'GET /api/spaces/s-1': given,
    'GET /api/spaces/s-1/pages/tree': { items: [], next_cursor: null },
    'GET /api/spaces/s-1/files': page([]),
    'POST /api/spaces/s-1/files/page': { page_id: 'p-9', title: 'Ablage' },
  })
  const app = await renderApp('/spaces/s-1/files')
  await app.user.upload(await screen.findByLabelText('Dateien ablegen', { selector: 'input' }), [
    makeFile('a.txt'),
    makeFile('b.txt'),
  ])
  await screen.findByText(/Der Rest folgt von selbst/)
  return app
}

describe('a file that waits is never sent under another person', () => {
  test('who signed in after her in this tab', async () => {
    const { queryClient } = await dropTwoFiles()
    act(() => {
      // As signing out and the next sign-in do (`features/auth/queries.ts`).
      queryClient.setQueryData(meQuery.queryKey, null)
      queryClient.removeQueries({ predicate: (q) => q.queryKey[0] !== 'auth' })
      who = 'ben'
      queryClient.setQueryData(meQuery.queryKey, makeMe([], { id: 'ben' }))
    })
    await pastTheWait()
    expect(sent).toEqual(['mia: a.txt'])
  })

  test('who signed in in another tab, which this one does not know', async () => {
    await dropTwoFiles()
    who = 'ben'
    expect(await screen.findByText(/nicht mehr hochgeladen/, {}, { timeout: 3000 })).toBeVisible()
    expect(screen.getByText('b.txt')).toBeInTheDocument()
    expect(sent).toEqual(['mia: a.txt'])
  })

  test('nor a page’s attachment, which says why', async () => {
    noteSignedIn('mia')
    api()
    const upload = hook(() => useUploadAttachment('p-1'))
    act(() => upload.current.mutate(makeFile('a.txt')))
    await waitFor(() => expect(sent).toHaveLength(1))
    who = 'ben'
    await waitFor(() => expect(upload.current.isError).toBe(true), { timeout: 3000 })
    expect((upload.current.error as ApiError).code).toBe('auth.person_changed')
    expect(sent).toEqual(['mia: a.txt'])
  })

  test('nor the files in the visual editor, those behind it included', async () => {
    noteSignedIn('mia')
    api()
    const editor = await boundEditor(paragraph(text('eins')))
    const uploads = new Uploads()
    const files = hook(() => useDroppedFiles('p-1', uploads))
    files.current.attach(editor)
    const given = [makeFile('a.txt'), makeFile('b.txt')]
    const clipboardData = { files: given, getData: () => '' }
    act(
      () =>
        void files.current.handlePaste(editor.view, { clipboardData } as unknown as ClipboardEvent),
    )
    await waitFor(() => expect(sent).toHaveLength(1))
    who = 'ben'
    noteSignedIn('ben')
    await act(() => uploads.settled())
    expect(sent).toEqual(['mia: a.txt'])
    expect(files.current.uploading).toBeNull()
    editor.destroy()
  })
})

test('with two spaces at once, leaving is asked about until the last is done', async () => {
  let go = () => {}
  const held = new Promise<void>((done) => (go = done))
  const stored = { status: 201, body: makeAttachment() }
  api({
    'POST /api/pages/p-1/attachments': stored,
    'POST /api/pages/p-2/attachments': () => held.then(() => stored),
  })
  const both = hook(() => ({ a: useDrop('s-1'), b: useDrop('s-2') }))
  act(() => both.current.b.start([makeFile('b.txt')], { page_id: 'p-2', title: 'B' }))
  act(() => both.current.a.start([makeFile('a.txt')], { page_id: 'p-1', title: 'A' }))
  await waitFor(() => expect(both.current.a.drop?.running).toBe(false))
  expect(leavingIsAskedAbout()).toBe(true)
  go()
  await waitFor(() => expect(both.current.b.drop?.running).toBe(false))
  expect(leavingIsAskedAbout()).toBe(false)
})

function leavingIsAskedAbout() {
  const event = new Event('beforeunload', { cancelable: true })
  window.dispatchEvent(event)
  return event.defaultPrevented
}
