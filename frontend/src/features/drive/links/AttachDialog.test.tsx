import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeDriveAccount, makeDriveItem, makeDriveLink } from '@/test/drive'
import { renderWithRouter } from '@/test/withRouter'
import type { Permission, SpaceRole } from '@/lib/api'
import { pageTarget } from '../target'
import { DriveLinks } from './DriveLinks'

const target = pageTarget('page-1', 'space-1')
const spaceAccount = makeDriveAccount({
  id: 'acc-space',
  label: 'Team-Ablage',
  ownership: 'space',
  space_id: 'space-1',
})
const folder = makeDriveLink({
  id: 'link-folder',
  title: 'Verträge',
  kind: 'folder',
  mime: 'application/vnd.google-apps.folder',
  via_space: true,
  target: 'space',
  page_id: null,
})

function api(extra: Record<string, unknown> = {}, permissions: Permission[] = ['drive.connect']) {
  return mockApi({
    'GET /api/auth/me': makeMe(permissions),
    'GET /api/spaces': page([makeSpace({ id: 'space-1', my_role: 'editor' })]),
    'GET /api/pages/:id/drive-links': page([]),
    'GET /api/spaces/:id/drive-links': page([folder]),
    'GET /api/spaces/:id/drive-account': spaceAccount,
    'GET /api/drive/accounts': page([makeDriveAccount(), spaceAccount]),
    'GET /api/drive/accounts/:id/browse': {
      items: [makeDriveItem()],
      next_cursor: null,
      truncated: false,
    },
    'GET /api/drive/links/:id/children': {
      items: [makeDriveItem({ id: 'file-3', name: 'Vertrag A.pdf' })],
      next_cursor: null,
      truncated: false,
    },
    'POST /api/pages/:id/drive-links': makeDriveLink(),
    ...extra,
  })
}

async function open(role: SpaceRole) {
  const shown = await renderWithRouter(<DriveLinks target={target} role={role} editable />)
  await shown.user.click(await screen.findByRole('button', { name: 'Drive-Datei anhängen' }))
  const dialog = await screen.findByRole('dialog', { name: 'Drive-Datei anhängen' })
  return { ...shown, dialog }
}

function sourcesOf(dialog: HTMLElement): string[] {
  const select = within(dialog).getByLabelText('Über') as HTMLSelectElement
  return [...select.options].map((option) => option.text)
}

describe('attaching a Drive file', () => {
  test('an editor attaches through her own connection or from a folder linked through the space, never the space’s whole connection', async () => {
    api()
    const { dialog } = await open('editor')
    await within(dialog).findByText('Plan.pdf')
    expect(sourcesOf(dialog)).toEqual(['Meine Verbindung „Arbeit“', 'Ordner „Verträge“'])
  })

  test('a moderator also attaches through the space’s connection', async () => {
    api()
    const { dialog } = await open('moderator')
    await within(dialog).findByText('Plan.pdf')
    expect(sourcesOf(dialog)).toEqual([
      'Meine Verbindung „Arbeit“',
      'Verbindung des Bereichs „Team-Ablage“',
      'Ordner „Verträge“',
    ])
  })

  test('her own connection starts at „Meine Ablage“, the space’s never does (R7-5)', async () => {
    const projects = makeDriveItem({
      id: 'folder-9',
      name: 'Projekte',
      kind: 'folder',
      mime: 'application/vnd.google-apps.folder',
    })
    api({
      'GET /api/drive/accounts/:id/browse': {
        items: [projects],
        next_cursor: null,
        truncated: false,
      },
    })
    const { user, dialog } = await open('moderator')
    const trail = async () => {
      await user.click(await within(dialog).findByRole('button', { name: 'Projekte' }))
      return within(dialog).findByRole('navigation', { name: 'Ordnerpfad' })
    }
    expect(within(await trail()).getByRole('button', { name: 'Meine Ablage' })).toBeInTheDocument()
    await user.selectOptions(
      within(dialog).getByLabelText('Über'),
      'Verbindung des Bereichs „Team-Ablage“',
    )
    const space = await trail()
    expect(
      within(space).getByRole('button', { name: 'Ablage der Bereichsverbindung' }),
    ).toBeInTheDocument()
    expect(within(dialog).queryByText('Meine Ablage')).toBeNull()
  })

  test('from a linked folder only what lies in it is offered, the AI lock chosen with it', async () => {
    const mocked = api({}, [])
    const { user, dialog } = await open('editor')
    expect(sourcesOf(dialog)).toEqual(['Ordner „Verträge“'])
    const item = (await within(dialog).findByText('Vertrag A.pdf')).closest('li')!
    await user.click(within(dialog).getByRole('checkbox', { name: /Für KI sperren/ }))
    await user.click(within(item).getByRole('button', { name: 'Anhängen' }))
    await waitFor(() =>
      expect(mocked.find('POST', '/api/pages/page-1/drive-links')).toHaveLength(1),
    )
    expect(mocked.find('POST', '/api/pages/page-1/drive-links')[0]!.body).toEqual({
      account_id: 'acc-space',
      file_id: 'file-3',
      no_ai: true,
    })
    expect(mocked.find('GET', '/api/drive/accounts')).toHaveLength(0)
  })

  test('a pasted address is attached by its id; text without one is refused in words', async () => {
    const mocked = api()
    const { user, dialog } = await open('editor')
    const field = within(dialog).getByLabelText('Drive-Adresse oder Datei-ID')
    await user.type(field, 'keine Adresse')
    await user.click(within(dialog).getByRole('button', { name: 'Diese Datei anhängen' }))
    expect(
      await within(dialog).findByText('Darin finde ich keine Drive-Datei.'),
    ).toBeInTheDocument()
    await user.clear(field)
    await user.type(field, 'https://docs.google.com/document/d/1AbC_def-123/edit')
    await user.click(within(dialog).getByRole('button', { name: 'Diese Datei anhängen' }))
    await waitFor(() =>
      expect(mocked.find('POST', '/api/pages/page-1/drive-links')).toHaveLength(1),
    )
    expect(mocked.find('POST', '/api/pages/page-1/drive-links')[0]!.body).toEqual({
      account_id: 'acc-1',
      file_id: '1AbC_def-123',
      no_ai: false,
    })
  })

  test('a refusal stays in the dialog in words', async () => {
    api({ 'POST /api/pages/:id/drive-links': apiError(409, 'drive.link_exists') })
    const { user, dialog } = await open('editor')
    const item = (await within(dialog).findByText('Plan.pdf')).closest('li')!
    await user.click(within(item).getByRole('button', { name: 'Anhängen' }))
    expect(await within(dialog).findByText('Diese Datei hängt hier schon.')).toBeInTheDocument()
  })

  test('without any connection she is sent to her profile', async () => {
    api({
      'GET /api/drive/accounts': page([]),
      'GET /api/spaces/:id/drive-account': apiError(404, 'drive.account_not_found'),
    })
    const { dialog } = await open('editor')
    expect(
      await within(dialog).findByText(
        /Du hast keine Drive-Verbindung, über die du anhängen kannst/,
      ),
    ).toBeInTheDocument()
    expect(within(dialog).getByRole('link', { name: 'Im Profil verbinden' })).toBeInTheDocument()
  })
})
