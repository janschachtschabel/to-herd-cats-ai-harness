import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page, type Call } from '@/test/api'
import { makeDriveLink } from '@/test/drive'
import { renderWithRouter } from '@/test/withRouter'
import type { Permission, SpaceRole } from '@/lib/api'
import { pageTarget } from '../target'
import { DriveLinks } from './DriveLinks'

const target = pageTarget('page-1', 'space-1')

function api(extra: Record<string, unknown> = {}, permissions: Permission[] = []) {
  return mockApi({
    'GET /api/auth/me': makeMe(permissions),
    'GET /api/spaces': page([makeSpace({ id: 'space-1', my_role: 'editor' })]),
    'GET /api/pages/:id/drive-links': page([makeDriveLink()]),
    ...extra,
  })
}

function show(role: SpaceRole = 'editor', editable = true) {
  return renderWithRouter(<DriveLinks target={target} role={role} editable={editable} />)
}

const details = (calls: Call[]) => calls.filter((c) => /\/api\/drive\/links\/[^/]+$/.test(c.path))

describe('Drive links of a page', () => {
  test('the list asks Google nothing: title, „Bei Google öffnen“, no details request', async () => {
    const mocked = api()
    await show()
    const row = await screen.findByRole('listitem', { name: 'Angebot 2027' })
    expect(within(row).getByRole('link', { name: 'Bei Google öffnen' })).toHaveAttribute(
      'href',
      'https://drive.google.com/open?id=file-1',
    )
    expect(mocked.find('GET', '/api/pages/page-1/drive-links')).toHaveLength(1)
    expect(details(mocked.calls)).toEqual([])
  })

  test('without access the details say so, and the title stays the one attached', async () => {
    const mocked = api({
      'GET /api/drive/links/:id': { access: false, file: null, link: makeDriveLink() },
    })
    const { user } = await show()
    const row = await screen.findByRole('listitem', { name: 'Angebot 2027' })
    await user.click(within(row).getByRole('button', { name: 'Details' }))
    expect(
      await within(row).findByText(
        'Du hast keinen Zugang zu dieser Datei. Du siehst nur ihren Titel.',
      ),
    ).toBeInTheDocument()
    expect(within(row).getByRole('link', { name: 'Bei Google öffnen' })).toBeInTheDocument()
    expect(details(mocked.calls)).toHaveLength(1)
  })

  test('with access the details show after opening, Google’s name of today beside', async () => {
    api({
      'GET /api/drive/links/:id': {
        access: true,
        file: {
          name: 'Angebot 2027 (final)',
          mime: 'application/vnd.google-apps.document',
          is_folder: false,
          size: null,
          modified: '2026-12-01T10:00:00Z',
        },
        link: makeDriveLink(),
      },
    })
    const { user } = await show()
    const row = await screen.findByRole('listitem', { name: 'Angebot 2027' })
    await user.click(within(row).getByRole('button', { name: 'Details' }))
    expect(await within(row).findByText('Angebot 2027 (final)')).toBeInTheDocument()
    expect(within(row).getByText('Heutiger Name')).toBeInTheDocument()
  })

  test('a file locked for AI elsewhere says so, never where', async () => {
    api({
      'GET /api/pages/:id/drive-links': page([
        makeDriveLink({ locked_elsewhere: true }),
        makeDriveLink({ id: 'link-2', title: 'Gesperrt', no_ai: true }),
      ]),
    })
    await show()
    const row = await screen.findByRole('listitem', { name: 'Angebot 2027' })
    expect(within(row).getByText('Anderswo für KI gesperrt')).toBeInTheDocument()
    const locked = screen.getByRole('listitem', { name: 'Gesperrt' })
    expect(within(locked).getByText('Für KI gesperrt')).toBeInTheDocument()
  })

  test('the lock is a moderator’s; an editor detaches only what is not locked', async () => {
    api({
      'GET /api/pages/:id/drive-links': page([
        makeDriveLink(),
        makeDriveLink({ id: 'link-2', title: 'Gesperrt', no_ai: true }),
      ]),
    })
    const { user } = await show('editor')
    const row = await screen.findByRole('listitem', { name: 'Angebot 2027' })
    await user.click(within(row).getByRole('button', { name: /^Weitere Aktionen/ }))
    expect(await screen.findByRole('menuitem', { name: 'Lösen' })).toBeInTheDocument()
    expect(screen.queryByRole('menuitem', { name: 'Für KI sperren' })).toBeNull()
    await user.keyboard('{Escape}')
    const locked = screen.getByRole('listitem', { name: 'Gesperrt' })
    await user.click(within(locked).getByRole('button', { name: /^Weitere Aktionen/ }))
    expect(await screen.findByRole('menuitem', { name: 'Titel aktualisieren' })).toBeInTheDocument()
    expect(screen.queryByRole('menuitem', { name: 'Lösen' })).toBeNull()
  })

  test('a moderator locks at the link’s version', async () => {
    const mocked = api({
      'PATCH /api/drive/links/:id': makeDriveLink({ no_ai: true, version: 2 }),
    })
    const { user } = await show('moderator')
    const row = await screen.findByRole('listitem', { name: 'Angebot 2027' })
    await user.click(within(row).getByRole('button', { name: /^Weitere Aktionen/ }))
    await user.click(await screen.findByRole('menuitem', { name: 'Für KI sperren' }))
    await waitFor(() => expect(mocked.find('PATCH', '/api/drive/links/link-1')).toHaveLength(1))
    expect(mocked.find('PATCH', '/api/drive/links/link-1')[0]!.body).toEqual({
      no_ai: true,
      version: 1,
    })
  })

  test('loading, empty for an editor, hidden for a reader, and a failure in words', async () => {
    let release = () => {}
    const held = new Promise<void>((resolve) => (release = resolve))
    api({ 'GET /api/pages/:id/drive-links': () => held.then(() => page([])) }, ['drive.connect'])
    const first = await show()
    expect(await screen.findByText('Wird geladen …')).toBeInTheDocument()
    release()
    expect(await screen.findByText('Noch keine Drive-Datei angehängt.')).toBeInTheDocument()
    first.unmount()

    api({ 'GET /api/pages/:id/drive-links': page([]) })
    const second = await show('viewer', false)
    await waitFor(() => expect(screen.queryByText('Drive-Dateien')).toBeNull())
    second.unmount()

    api({ 'GET /api/pages/:id/drive-links': apiError(404, 'page.not_found') })
    await show()
    expect(await screen.findByRole('alert')).toBeInTheDocument()
  })

  test('with Drive switched off an editor is offered no attaching, and an empty list hides', async () => {
    // Without `drive.connect` (Drive off) no connection is active: nothing could be attached.
    api({ 'GET /api/pages/:id/drive-links': page([]) })
    const empty = await show('editor', true)
    await waitFor(() => expect(screen.queryByText('Drive-Dateien')).toBeNull())
    expect(screen.queryByRole('button', { name: 'Drive-Datei anhängen' })).toBeNull()
    empty.unmount()

    // What is linked stays listed, and she may still detach it.
    api()
    await show('editor', true)
    expect(await screen.findByText('Drive-Dateien')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Drive-Datei anhängen' })).toBeNull()
  })

  test('a folder linked through the space’s connection still offers attaching from it', async () => {
    api({
      'GET /api/pages/:id/drive-links': page([makeDriveLink({ kind: 'folder', via_space: true })]),
    })
    await show('editor', true)
    expect(await screen.findByRole('button', { name: 'Drive-Datei anhängen' })).toBeInTheDocument()
  })
})
