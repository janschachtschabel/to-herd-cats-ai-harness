import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import {
  apiError,
  makeAttachment,
  makeMe,
  makePage,
  makeSpace,
  mockApi,
  nodeOf,
  page,
} from '@/test/api'
import { makeDriveItem, makeDriveLink } from '@/test/drive'
import { renderWithRouter } from '@/test/withRouter'
import { useAttachments } from '@/features/wiki/attachments/queries'
import type { DriveLink } from '../queries'
import { DriveLinks } from '../links/DriveLinks'
import { DriveSearchPage } from '../search/DriveSearchPage'
import { pageTarget } from '../target'
import { CopyDialog } from './CopyDialog'

const home = makeSpace({ id: 'space-1', name: 'Vertrieb', my_role: 'editor' })
const other = makeSpace({ id: 'space-2', name: 'Alle', my_role: 'editor' })
const holder = makePage({ id: 'page-1', space_id: 'space-1', title: 'Angebote', path: 'angebote' })
const child = makePage({ id: 'page-3', space_id: 'space-1', title: 'Kunden', parent_id: 'page-2' })
const sibling = makePage({ id: 'page-2', space_id: 'space-1', title: 'Kunden', path: 'kunden' })
const elsewhere = makePage({ id: 'page-9', space_id: 'space-2', title: 'Start', path: 'start' })
const PDF = 'application/pdf'
const NAME = 'Als Anhang kopieren'

function api(extra: Record<string, unknown> = {}) {
  return mockApi({
    'GET /api/auth/me': makeMe(['drive.connect']),
    'GET /api/spaces': page([home, other]),
    'GET /api/spaces/space-1/pages/tree': page([nodeOf(holder), nodeOf(sibling)]),
    'GET /api/spaces/space-2/pages/tree': page([nodeOf(elsewhere)]),
    ...extra,
  })
}

function show(link: DriveLink, fileId: string | null = null) {
  return renderWithRouter(
    <CopyDialog link={link} fileId={fileId} spaces={[home, other]} open onOpenChange={() => {}} />,
  )
}

const made = makeAttachment({ id: 'f-1', page_id: 'page-2', filename: 'Plan.pdf', no_ai: true })

describe('copying a Drive file as an attachment', () => {
  test('starts at the page the link hangs on; the made file and its lock are said', async () => {
    const mocked = api({
      'POST /api/drive/links/:id/attachment': { status: 201, body: made },
    })
    const { user } = await show(makeDriveLink({ mime: PDF }), 'file-7')
    const dialog = await screen.findByRole('dialog', { name: NAME })
    const target = within(dialog).getByLabelText('Seite')
    await waitFor(() => expect(target).toHaveValue('page-1'))
    expect(within(dialog).getByLabelText('Bereich')).toHaveValue('space-1')
    await user.selectOptions(target, 'page-2')
    await user.click(within(dialog).getByRole('button', { name: 'Kopieren' }))
    expect(
      await within(dialog).findByText('„Plan.pdf“ hängt jetzt an der Seite „Kunden“.'),
    ).toBeInTheDocument()
    expect(within(dialog).getByText('Der Anhang ist für KI gesperrt.')).toBeInTheDocument()
    expect(within(dialog).getByRole('link', { name: 'Seite öffnen' })).toHaveAttribute(
      'href',
      '/go/page/page-2',
    )
    expect(mocked.find('POST', '/api/drive/links/link-1/attachment').map((c) => c.body)).toEqual([
      { page_id: 'page-2', file_id: 'file-7' },
    ])
  })

  test('another space offers its own pages, says so, and needs one chosen', async () => {
    const mocked = api({
      'POST /api/drive/links/:id/attachment': { status: 201, body: made },
    })
    const { user } = await show(makeDriveLink({ mime: PDF }))
    const dialog = await screen.findByRole('dialog', { name: NAME })
    await user.selectOptions(within(dialog).getByLabelText('Bereich'), 'space-2')
    await within(dialog).findByRole('option', { name: 'Start' })
    expect(within(dialog).queryByRole('option', { name: 'Kunden' })).toBeNull()
    expect(
      within(dialog).getByText(/in einem anderen Bereich als die Verknüpfung/),
    ).toBeInTheDocument()
    expect(within(dialog).getByRole('button', { name: 'Kopieren' })).toBeDisabled()
    await user.selectOptions(within(dialog).getByLabelText('Seite'), 'page-9')
    await user.click(within(dialog).getByRole('button', { name: 'Kopieren' }))
    await waitFor(() =>
      expect(mocked.find('POST', '/api/drive/links/link-1/attachment')[0]?.body).toEqual({
        page_id: 'page-9',
      }),
    )
  })

  test('a space without AI says the attachment will be locked', async () => {
    api({ 'GET /api/spaces': page([{ ...home, ai_policy: 'none' }, other]) })
    await show(makeDriveLink({ mime: PDF }))
    expect(
      await screen.findByText(
        'Der Bereich der Verknüpfung lässt keine KI zu: der Anhang wird für KI gesperrt.',
      ),
    ).toBeInTheDocument()
  })

  test('subpages are indented so that a browser keeps it', async () => {
    api({
      'GET /api/spaces/space-1/pages/tree': page([nodeOf(holder), nodeOf(sibling), nodeOf(child)]),
    })
    await show(makeDriveLink({ mime: PDF }))
    const target = within(await screen.findByRole('dialog', { name: NAME })).getByLabelText('Seite')
    await waitFor(() =>
      expect(
        within(target)
          .getAllByRole('option', { hidden: true })
          .map((o) => o.textContent),
      ).toEqual(['Seite wählen …', 'Angebote', 'Kunden', '\u00a0\u00a0Kunden']),
    )
  })

  test('while it runs a status says so; closed, the copy goes on and the files are read again', async () => {
    let answer: (reply: object) => void = () => {}
    const waiting = new Promise<object>((resolve) => (answer = resolve))
    const mocked = api({
      'POST /api/drive/links/:id/attachment': () => waiting,
      'GET /api/pages/page-1/attachments': page([]),
      'GET /api/pages/page-1/drive-links': page([makeDriveLink({ title: 'Plan', mime: PDF })]),
    })
    function Files() {
      useAttachments('page-1')
      return <DriveLinks target={pageTarget('page-1', 'space-1')} role="editor" editable />
    }
    const { user } = await renderWithRouter(<Files />)
    const files = () => mocked.find('GET', '/api/pages/page-1/attachments').length
    const open = await screen.findByRole('button', { name: NAME })
    await waitFor(() => expect(files()).toBe(1))
    await user.click(open)
    const dialog = await screen.findByRole('dialog', { name: NAME })
    const send = within(dialog).getByRole('button', { name: 'Kopieren' })
    await waitFor(() => expect(send).toBeEnabled())
    expect(within(dialog).getByRole('status')).toBeEmptyDOMElement()
    await user.click(send)
    await waitFor(() =>
      expect(within(dialog).getByRole('status')).toHaveTextContent(/die Kopie läuft weiter/),
    )
    expect(within(dialog).getByRole('button', { name: 'Wird kopiert …' })).toBeDisabled()
    await user.click(within(dialog).getAllByRole('button', { name: 'Schließen' })[0]!)
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    answer({ status: 201, body: { ...made, page_id: 'page-1' } })
    await waitFor(() => expect(files()).toBe(2))
  })

  test('a refusal is said in words and keeps the choice', async () => {
    api({
      'POST /api/drive/links/:id/attachment': apiError(415, 'attachment.type_not_allowed'),
    })
    const { user } = await show(makeDriveLink({ mime: PDF }))
    const dialog = await screen.findByRole('dialog', { name: NAME })
    const send = within(dialog).getByRole('button', { name: 'Kopieren' })
    await waitFor(() => expect(send).toBeEnabled())
    await user.click(send)
    expect(
      await within(dialog).findByText('Diese Art von Datei ist als Anhang nicht erlaubt.'),
    ).toBeInTheDocument()
    expect(within(dialog).getByLabelText('Seite')).toHaveValue('page-1')
  })

  test('pages that do not load are said, and nothing can be sent', async () => {
    api({ 'GET /api/spaces/space-1/pages/tree': apiError(403, 'permission.denied') })
    await show(makeDriveLink({ mime: PDF }))
    const dialog = await screen.findByRole('dialog', { name: NAME })
    expect(
      await within(dialog).findByText('Die Seiten des Bereichs ließen sich nicht laden.'),
    ).toBeInTheDocument()
    expect(within(dialog).getByRole('button', { name: 'Kopieren' })).toBeDisabled()
  })

  test('it is offered for a file with bytes, to whoever edits pages somewhere', async () => {
    const pdf = makeDriveLink({ id: 'l-pdf', title: 'Plan', mime: PDF })
    const doc = makeDriveLink({ id: 'l-doc', title: 'Konzept' })
    api({ 'GET /api/pages/page-1/drive-links': page([pdf, doc]) })
    const links = <DriveLinks target={pageTarget('page-1', 'space-1')} role="editor" editable />
    const { user, unmount } = await renderWithRouter(links)
    const plan = await screen.findByRole('listitem', { name: 'Plan' })
    const open = await within(plan).findByRole('button', { name: NAME })
    const concept = screen.getByRole('listitem', { name: 'Konzept' })
    expect(within(concept).queryByRole('button', { name: NAME })).toBeNull()
    // The take-over of a file that does not convert points to the copy.
    await user.click(within(plan).getByRole('button', { name: 'Als Seite übernehmen' }))
    expect(
      await screen.findByText(/Du kannst sie als Anhang an eine Seite kopieren/),
    ).toBeInTheDocument()
    await user.keyboard('{Escape}')
    await user.click(open)
    expect(await screen.findByRole('dialog', { name: NAME })).toBeInTheDocument()
    unmount()

    api({
      'GET /api/spaces': page([makeSpace({ ...home, my_role: 'viewer' })]),
      'GET /api/pages/page-1/drive-links': page([pdf]),
    })
    await renderWithRouter(links)
    await screen.findByRole('listitem', { name: 'Plan' })
    expect(screen.queryByRole('button', { name: NAME })).toBeNull()
  })

  test('a file found by the search is copied through the link it was found by', async () => {
    const hit = { file: makeDriveItem(), link: makeDriveLink({ kind: 'folder', title: 'Ablage' }) }
    const mocked = api({
      'GET /api/drive/search': { items: [hit], next_cursor: null, truncated: false },
      'POST /api/drive/links/:id/attachment': { status: 201, body: made },
    })
    const { user } = await renderWithRouter(<DriveSearchPage q="Plan" onSearch={() => {}} />)
    await user.click(await screen.findByRole('button', { name: NAME }))
    const dialog = await screen.findByRole('dialog', { name: NAME })
    const send = within(dialog).getByRole('button', { name: 'Kopieren' })
    await waitFor(() => expect(send).toBeEnabled())
    await user.click(send)
    await waitFor(() =>
      expect(mocked.find('POST', '/api/drive/links/link-1/attachment')[0]?.body).toEqual({
        page_id: 'page-1',
        file_id: 'file-2',
      }),
    )
  })
})
