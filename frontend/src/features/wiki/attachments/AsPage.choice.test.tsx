// RA6-2 and RA6-6 (review M5 rest Task 6): what the dialog sends is what it shows, and
// a running request cannot be left or sent twice.
import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { Schemas } from '@/lib/api'
import { apiError, makeAttachment, makePage, makeSpace, mockApi, nodeOf, page } from '@/test/api'
import { renderWithRouter } from '@/test/withRouter'
import { AsPageDialog } from './AsPageDialog'

const done: Schemas['ConversionOut'] = {
  state: 'done',
  error_code: null,
  truncated: false,
  converted_at: '2026-12-18T10:00:00Z',
  switched_off: false,
  version: 2,
}
const home = makeSpace({ id: 'space-1', name: 'Vertrieb', my_role: 'editor' })
const holder = makePage({ id: 'page-1', space_id: 'space-1', title: 'Angebote', path: 'angebote' })
const other = makePage({ id: 'page-2', space_id: 'space-1', title: 'Kunden', path: 'kunden' })
const file = makeAttachment({ id: 'f-1', page_id: 'page-1', filename: 'a.csv', conversion: done })
const made = {
  status: 201,
  body: { page: makePage({ id: 'p-new', space_id: 'space-1', path: 'a' }), truncated: false },
}

function gate() {
  let open = () => {}
  const opened = new Promise<void>((resolve) => (open = resolve))
  return { open: () => open(), opened }
}

function show(onOpenChange: (open: boolean) => void = () => {}) {
  return renderWithRouter(
    <AsPageDialog
      attachment={file}
      page={holder}
      spaces={[home]}
      open
      onOpenChange={onOpenChange}
    />,
  )
}

function sentParent(api: ReturnType<typeof mockApi>) {
  return (api.find('POST', '/api/attachments/f-1/page')[0]!.body as { parent_id: string | null })
    .parent_id
}

describe('the parent of a page made from a file', () => {
  test('while the tree loads, nothing can be sent; then the file’s page is sent', async () => {
    const tree = gate()
    const api = mockApi({
      'GET /api/spaces/space-1/pages/tree': async () => {
        await tree.opened
        return page([nodeOf(holder)])
      },
      'POST /api/attachments/:id/page': made,
    })
    const { user } = await show()
    const dialog = await screen.findByRole('dialog', { name: 'Als Seite anlegen' })
    expect(within(dialog).getByRole('button', { name: 'Seite anlegen' })).toBeDisabled()
    tree.open()
    await waitFor(() => expect(within(dialog).getByLabelText('Elternseite')).toHaveValue('page-1'))
    await user.click(within(dialog).getByRole('button', { name: 'Seite anlegen' }))
    await waitFor(() => expect(api.find('POST', '/api/attachments/f-1/page')).toHaveLength(1))
    expect(sentParent(api)).toBe('page-1')
  })

  test('a tree that fails is said, and the top level shown is the top level sent', async () => {
    const api = mockApi({
      'GET /api/spaces/space-1/pages/tree': apiError(503, 'storage.unavailable'),
      'POST /api/attachments/:id/page': made,
    })
    const { user } = await show()
    const dialog = await screen.findByRole('dialog', { name: 'Als Seite anlegen' })
    expect(
      await within(dialog).findByText(
        'Die Seiten des Bereichs ließen sich nicht laden: die Seite wird auf der obersten Ebene angelegt.',
      ),
    ).toBeInTheDocument()
    expect(within(dialog).getByLabelText('Elternseite')).toHaveValue('')
    await user.click(within(dialog).getByRole('button', { name: 'Seite anlegen' }))
    await waitFor(() => expect(api.find('POST', '/api/attachments/f-1/page')).toHaveLength(1))
    expect(sentParent(api)).toBeNull()
  })

  test('a tree without the file’s page sends the top level it shows', async () => {
    const api = mockApi({
      'GET /api/spaces/space-1/pages/tree': page([nodeOf(other)]),
      'POST /api/attachments/:id/page': made,
    })
    const { user } = await show()
    const dialog = await screen.findByRole('dialog', { name: 'Als Seite anlegen' })
    await waitFor(() =>
      expect(within(dialog).getByRole('button', { name: 'Seite anlegen' })).toBeEnabled(),
    )
    expect(within(dialog).getByLabelText('Elternseite')).toHaveValue('')
    await user.click(within(dialog).getByRole('button', { name: 'Seite anlegen' }))
    await waitFor(() => expect(api.find('POST', '/api/attachments/f-1/page')).toHaveLength(1))
    expect(sentParent(api)).toBeNull()
  })
})

describe('a running request', () => {
  test('cannot be cancelled, escaped or sent twice; its result is shown', async () => {
    const answer = gate()
    const closed: boolean[] = []
    const api = mockApi({
      'GET /api/spaces/space-1/pages/tree': page([nodeOf(holder)]),
      'POST /api/attachments/:id/page': async () => {
        await answer.opened
        return made
      },
    })
    const { user } = await show((next) => closed.push(next))
    const dialog = await screen.findByRole('dialog', { name: 'Als Seite anlegen' })
    await waitFor(() => expect(within(dialog).getByLabelText('Elternseite')).toHaveValue('page-1'))
    await user.click(within(dialog).getByRole('button', { name: 'Seite anlegen' }))
    await waitFor(() => expect(api.find('POST', '/api/attachments/f-1/page')).toHaveLength(1))
    expect(within(dialog).getByRole('button', { name: 'Abbrechen' })).toBeDisabled()
    expect(within(dialog).getByRole('button', { name: 'Seite anlegen' })).toBeDisabled()
    await user.keyboard('{Escape}')
    expect(closed).toEqual([])
    answer.open()
    expect(await within(dialog).findByRole('link', { name: 'Seite öffnen' })).toBeInTheDocument()
    expect(api.find('POST', '/api/attachments/f-1/page')).toHaveLength(1)
  })
})
