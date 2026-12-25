import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, makePage, makeSpace, mockApi, page } from '@/test/api'
import { makeDriveLink } from '@/test/drive'
import { renderWithRouter } from '@/test/withRouter'
import type { DriveLink } from '../queries'
import { TakeOverDialog } from './TakeOverDialog'

const home = makeSpace({ id: 'space-1', name: 'Vertrieb', my_role: 'editor' })
const other = makeSpace({ id: 'space-2', name: 'Alle', my_role: 'editor' })

function api(extra: Record<string, unknown> = {}) {
  return mockApi({
    'GET /api/auth/me': makeMe([]),
    'GET /api/spaces': page([home, other]),
    ...extra,
  })
}

function show(
  link: DriveLink,
  { fileId = null as string | null, convertible = link.convertible } = {},
) {
  return renderWithRouter(
    <TakeOverDialog
      link={link}
      fileId={fileId}
      convertible={convertible}
      copyable={false}
      spaces={[home, other]}
      open
      onOpenChange={() => {}}
    />,
  )
}

describe('taking a Drive file over as a page', () => {
  test('a type that does not convert is said in words, and nothing is offered', async () => {
    const mocked = api()
    await show(makeDriveLink(), { fileId: 'file-9', convertible: false })
    const dialog = await screen.findByRole('dialog', { name: 'Als Seite übernehmen' })
    expect(
      within(dialog).getByText('Diese Art von Datei lässt sich nicht als Seite übernehmen.'),
    ).toBeInTheDocument()
    expect(within(dialog).queryByRole('button', { name: 'Übernehmen' })).toBeNull()
    expect(mocked.calls.filter((c) => c.method === 'POST')).toEqual([])
  })

  test('a locked file says the page will be locked too; any other that it may be', async () => {
    api()
    const locked = await show(makeDriveLink({ no_ai: true }))
    expect(
      await screen.findByText('Die Datei ist für KI gesperrt: die neue Seite wird es auch.'),
    ).toBeInTheDocument()
    locked.unmount()

    api()
    await show(makeDriveLink())
    expect(
      await screen.findByText(
        'Ist die Datei, ein Ordner darüber oder die übergeordnete Seite für KI gesperrt, wird die neue Seite es auch.',
      ),
    ).toBeInTheDocument()
  })

  test('a space without AI says the page will be locked, whatever space it goes to', async () => {
    api({ 'GET /api/spaces': page([{ ...home, ai_policy: 'none' }, other]) })
    const { user } = await show(makeDriveLink())
    const said =
      'Der Bereich der Verknüpfung lässt keine KI zu: die neue Seite und ihre Verknüpfung zur Datei werden für KI gesperrt. Agenten lesen die Datei dann auch in anderen Bereichen nicht mehr.'
    expect(await screen.findByText(said)).toBeInTheDocument()
    await user.selectOptions(screen.getByLabelText('Bereich'), 'space-2')
    expect(screen.getByText(said)).toBeInTheDocument()
    expect(screen.queryByText(/irgendwo für KI gesperrt/)).toBeNull()
  })

  test('another space than the link’s is named as such; the made page is offered', async () => {
    const made = makePage({
      id: 'page-new',
      space_id: 'space-2',
      title: 'Angebot 2027',
      path: 'angebot-2027',
      no_ai: true,
    })
    const mocked = api({
      'POST /api/drive/links/:id/page': {
        status: 201,
        body: { link: makeDriveLink(), page: made, truncated: true },
      },
    })
    const { user } = await show(makeDriveLink(), { fileId: 'file-7' })
    const dialog = await screen.findByRole('dialog', { name: 'Als Seite übernehmen' })
    await user.selectOptions(within(dialog).getByLabelText('Bereich'), 'space-2')
    expect(
      within(dialog).getByText(/in einem anderen Bereich als die Verknüpfung/),
    ).toBeInTheDocument()
    await user.click(within(dialog).getByRole('button', { name: 'Übernehmen' }))
    expect(
      await within(dialog).findByText('Die Seite „Angebot 2027“ ist angelegt.'),
    ).toBeInTheDocument()
    expect(within(dialog).getByText('Sie ist für KI gesperrt.')).toBeInTheDocument()
    expect(
      within(dialog).getByText('Der Inhalt war zu lang und wurde gekürzt.'),
    ).toBeInTheDocument()
    expect(within(dialog).getByRole('link', { name: 'Seite öffnen' })).toHaveAttribute(
      'href',
      '/spaces/space-2/p/angebot-2027',
    )
    await waitFor(() => expect(mocked.find('POST', '/api/drive/links/link-1/page')).toHaveLength(1))
    expect(mocked.find('POST', '/api/drive/links/link-1/page')[0]!.body).toEqual({
      space_id: 'space-2',
      file_id: 'file-7',
    })
  })

  test('a refusal is said in words and the dialog stays', async () => {
    api({ 'POST /api/drive/links/:id/page': apiError(413, 'drive.file_too_large') })
    const { user } = await show(makeDriveLink())
    const dialog = await screen.findByRole('dialog', { name: 'Als Seite übernehmen' })
    await user.click(within(dialog).getByRole('button', { name: 'Übernehmen' }))
    expect(
      await within(dialog).findByText('Die Datei ist zu groß, um sie zu übernehmen.'),
    ).toBeInTheDocument()
  })
})
