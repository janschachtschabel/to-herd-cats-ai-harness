import { screen, waitFor } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { Space } from '@/lib/api'
import { apiError, type Call, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeFile } from '@/test/nodeFile'
import { renderApp } from '@/test/render'

const FILE = {
  id: 'f-1',
  page_id: 'p-1',
  page_title: 'Angebote',
  filename: 'preise.csv',
  mime: 'text/csv',
  size: 2048,
  url: '/api/attachments/f-1',
  no_ai: false,
  created_at: '2026-12-01T08:00:00Z',
  conversion: null,
}

function filesApi(space: Partial<Space> = {}, more: Parameters<typeof mockApi>[0] = {}) {
  const given = makeSpace({ id: 's-1', name: 'Vertrieb', my_role: 'editor', ...space })
  return mockApi({
    'GET /api/auth/me': makeMe([], { id: 'mia' }),
    'GET /api/spaces': page([given]),
    'GET /api/spaces/s-1': given,
    'GET /api/spaces/s-1/pages/tree': { items: [], next_cursor: null },
    'GET /api/spaces/s-1/files': page([FILE]),
    'POST /api/spaces/s-1/files/page': { page_id: 'p-9', title: 'Ablage' },
    'POST /api/pages/p-9/attachments': { status: 201, body: FILE },
    ...more,
  })
}

const input = () => screen.findByLabelText('Dateien ablegen', { selector: 'input' })
const files = ['a.txt', 'b.exe', 'c.txt'].map((name) => makeFile(name))

describe("a space's files", () => {
  test('are listed with their page and searched by name', async () => {
    const api = filesApi()
    const { user } = await renderApp('/spaces/s-1/files')
    expect(await screen.findByRole('link', { name: 'preise.csv' })).toHaveAttribute(
      'href',
      '/api/attachments/f-1',
    )
    expect(screen.getByRole('link', { name: 'Angebote' })).toHaveAttribute(
      'href',
      expect.stringContaining('/go/page/p-1'),
    )
    expect(screen.getByRole('link', { name: 'Dateien', current: 'page' })).toBeInTheDocument()
    await user.type(screen.getByLabelText('Dateien nach Namen suchen'), 'preis')
    await waitFor(() =>
      expect(api.find('GET', '/api/spaces/s-1/files').at(-1)?.query.get('q')).toBe('preis'),
    )
  })

  test('several are put down at once, on the page for loose files', async () => {
    const api = filesApi()
    const { user } = await renderApp('/spaces/s-1/files')
    await user.upload(await input(), files)
    expect(
      await screen.findByText('3 Dateien liegen jetzt auf der Seite „Ablage“.'),
    ).toBeInTheDocument()
    const sent = api.find('POST', '/api/pages/p-9/attachments')
    expect(sent.map((call) => call.query.get('filename'))).toEqual(['a.txt', 'b.exe', 'c.txt'])
    await waitFor(() => expect(api.find('GET', '/api/spaces/s-1/files').length).toBeGreaterThan(1))
  })

  test('a refused one is named and stops none of the others', async () => {
    const api = filesApi(
      {},
      {
        'POST /api/pages/p-9/attachments': (call: Call) =>
          call.query.get('filename') === 'b.exe'
            ? apiError(415, 'attachment.type_not_allowed')
            : { status: 201, body: FILE },
      },
    )
    const { user } = await renderApp('/spaces/s-1/files')
    await user.upload(await input(), files)
    expect(await screen.findByRole('alert')).toHaveTextContent('b.exe')
    expect(screen.getByText('2 Dateien liegen jetzt auf der Seite „Ablage“.')).toBeInTheDocument()
    await waitFor(() => expect(api.find('GET', '/api/spaces/s-1/files').length).toBeGreaterThan(1))
  })

  test('a viewer reads and puts nothing down', async () => {
    filesApi({ my_role: 'viewer' })
    await renderApp('/spaces/s-1/files')
    await screen.findByRole('link', { name: 'preise.csv' })
    expect(screen.queryByRole('button', { name: 'Dateien ablegen' })).toBeNull()
  })
})

describe("one's own space", () => {
  test('says what it is for and who sees it, and how to begin', async () => {
    filesApi({ kind: 'personal', owner_user_id: 'mia', my_role: 'admin' })
    await renderApp('/spaces/s-1')
    expect(await screen.findByText(/Dein eigener Platz für Notizen/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Erste Seite anlegen' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Dateien ablegen' })).toHaveAttribute(
      'href',
      '/spaces/s-1/files',
    )
  })

  test("another person's says nothing of that", async () => {
    filesApi({ kind: 'personal', owner_user_id: 'ben', my_role: 'admin' })
    await renderApp('/spaces/s-1')
    await screen.findByRole('link', { name: 'Dateien' })
    expect(screen.queryByText(/Dein eigener Platz/)).toBeNull()
  })
})
