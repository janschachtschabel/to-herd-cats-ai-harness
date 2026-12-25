import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { Attachment, Schemas } from '@/lib/api'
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
const other = makeSpace({ id: 'space-2', name: 'Alle', my_role: 'editor' })
const holder = makePage({ id: 'page-1', space_id: 'space-1', title: 'Angebote', path: 'angebote' })
const sibling = makePage({ id: 'page-2', space_id: 'space-1', title: 'Kunden', path: 'kunden' })
const elsewhere = makePage({ id: 'page-9', space_id: 'space-2', title: 'Start', path: 'start' })

function api(extra: Record<string, unknown> = {}) {
  return mockApi({
    'GET /api/spaces/space-1/pages/tree': page([nodeOf(holder), nodeOf(sibling)]),
    'GET /api/spaces/space-2/pages/tree': page([nodeOf(elsewhere)]),
    ...extra,
  })
}

function show(file: Attachment, pageNoAi = false) {
  return renderWithRouter(
    <AsPageDialog
      attachment={file}
      page={{ ...holder, no_ai: pageNoAi }}
      spaces={[home, other]}
      open
      onOpenChange={() => {}}
    />,
  )
}

const file = makeAttachment({
  id: 'f-1',
  page_id: 'page-1',
  filename: 'bericht 2026.final.csv',
  conversion: done,
})

describe('a page made from a converted file', () => {
  test('starts in the file’s space, below its page, titled by its name', async () => {
    api()
    await show(file)
    const dialog = await screen.findByRole('dialog', { name: 'Als Seite anlegen' })
    expect(within(dialog).getByLabelText('Bereich')).toHaveValue('space-1')
    await waitFor(() => expect(within(dialog).getByLabelText('Elternseite')).toHaveValue('page-1'))
    expect(within(dialog).getByLabelText('Titel')).toHaveValue('bericht 2026.final')
    expect(
      within(dialog).getByText(
        'Ist die Datei, ihre Seite, ihr Bereich oder die übergeordnete Seite für KI gesperrt, wird die neue Seite es auch.',
      ),
    ).toBeInTheDocument()
  })

  test('a locked file or page says the page will be locked; a cut text says so', async () => {
    api()
    const locked = await show(
      makeAttachment({ ...file, no_ai: true, conversion: { ...done, truncated: true } }),
    )
    expect(
      await screen.findByText(
        'Die Datei oder ihre Seite ist für KI gesperrt: die neue Seite wird es auch.',
      ),
    ).toBeInTheDocument()
    expect(
      screen.getByText(
        'Der Text der Datei wurde gekürzt: die neue Seite enthält nur seinen Anfang.',
      ),
    ).toBeInTheDocument()
    locked.unmount()

    api()
    await show(file, true)
    expect(
      await screen.findByText(
        'Die Datei oder ihre Seite ist für KI gesperrt: die neue Seite wird es auch.',
      ),
    ).toBeInTheDocument()
  })

  test('another space starts at the top; the made page is offered', async () => {
    const made = makePage({
      id: 'p-new',
      space_id: 'space-2',
      title: 'Bericht',
      path: 'bericht',
      no_ai: true,
    })
    const mocked = api({
      'POST /api/attachments/:id/page': { status: 201, body: { page: made, truncated: true } },
    })
    const { user } = await show(file)
    const dialog = await screen.findByRole('dialog', { name: 'Als Seite anlegen' })
    await user.selectOptions(within(dialog).getByLabelText('Bereich'), 'space-2')
    await waitFor(() => expect(within(dialog).getByLabelText('Elternseite')).toHaveValue(''))
    await within(dialog).findByRole('option', { name: /Start/ })
    const title = within(dialog).getByLabelText('Titel')
    await user.clear(title)
    await user.type(title, '  Bericht  ')
    await user.click(within(dialog).getByRole('button', { name: 'Seite anlegen' }))
    expect(
      await within(dialog).findByText('Der Entwurf „Bericht“ ist angelegt.'),
    ).toBeInTheDocument()
    expect(within(dialog).getByText('Er ist für KI gesperrt, wie die Datei.')).toBeInTheDocument()
    expect(within(dialog).getByText('Er enthält nur den Anfang der Datei.')).toBeInTheDocument()
    expect(within(dialog).getByRole('link', { name: 'Seite öffnen' })).toHaveAttribute(
      'href',
      '/spaces/space-2/p/bericht',
    )
    expect(mocked.find('POST', '/api/attachments/f-1/page')[0]!.body).toEqual({
      space_id: 'space-2',
      parent_id: null,
      title: 'Bericht',
    })
  })

  test('an empty title leaves the name to the server', async () => {
    const made = makePage({ id: 'p-new', space_id: 'space-1', path: 'x' })
    const mocked = api({
      'POST /api/attachments/:id/page': { status: 201, body: { page: made, truncated: false } },
    })
    const { user } = await show(file)
    const dialog = await screen.findByRole('dialog', { name: 'Als Seite anlegen' })
    await waitFor(() => expect(within(dialog).getByLabelText('Elternseite')).toHaveValue('page-1'))
    await user.clear(within(dialog).getByLabelText('Titel'))
    await user.click(within(dialog).getByRole('button', { name: 'Seite anlegen' }))
    await waitFor(() => expect(mocked.find('POST', '/api/attachments/f-1/page')).toHaveLength(1))
    expect(mocked.find('POST', '/api/attachments/f-1/page')[0]!.body).toEqual({
      space_id: 'space-1',
      parent_id: 'page-1',
      title: null,
    })
  })

  test('a 409 reloads the file’s state, says so and keeps the input', async () => {
    api({
      'POST /api/attachments/:id/page': apiError(409, 'attachment.not_converted', 'x', {
        state: 'queued',
      }),
    })
    const { user } = await show(file)
    const dialog = await screen.findByRole('dialog', { name: 'Als Seite anlegen' })
    const title = within(dialog).getByLabelText('Titel')
    await user.clear(title)
    await user.type(title, 'Eigener Titel')
    await user.click(within(dialog).getByRole('button', { name: 'Seite anlegen' }))
    expect(
      await within(dialog).findByText('Die Datei ist noch nicht umgewandelt.'),
    ).toBeInTheDocument()
    expect(
      within(dialog).getByText(
        'Der Zustand der Datei hat sich inzwischen geändert und wurde neu geladen. Deine Eingaben sind geblieben.',
      ),
    ).toBeInTheDocument()
    expect(within(dialog).getByLabelText('Titel')).toHaveValue('Eigener Titel')
  })
})
