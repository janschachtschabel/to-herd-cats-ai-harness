import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page, type Call } from '@/test/api'
import { makeDriveItem, makeDriveLink } from '@/test/drive'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { renderWithRouter } from '@/test/withRouter'
import { invalidateFor } from '@/features/messaging/live'
import type { LiveEvent } from '@/lib/live'
import { DriveLinks } from './links/DriveLinks'
import { FolderBrowser } from './pick/FolderBrowser'
import { pageTarget } from './target'

/** Proofs of the M11 task 7 review (`.superpowers/sdd/m11/review-task-7.md`); each
 *  fails at `f38e144`. */

const details = (calls: Call[]) => calls.filter((c) => /\/api\/drive\/links\/[^/]+$/.test(c.path))

describe('review M11 task 7', () => {
  test('R7-1: nothing asks Google again on its own, not even when access changed', async () => {
    const mocked = mockApi({
      'GET /api/auth/me': makeMe([]),
      'GET /api/spaces': page([makeSpace({ id: 'space-1', my_role: 'editor' })]),
      'GET /api/pages/:id/drive-links': page([makeDriveLink()]),
      'GET /api/drive/links/:id': { access: false, file: null, link: makeDriveLink() },
    })
    const { user, queryClient } = await renderWithRouter(
      <DriveLinks target={pageTarget('page-1', 'space-1')} role="editor" editable />,
    )
    const row = await screen.findByRole('listitem', { name: 'Angebot 2027' })
    await user.click(within(row).getByRole('button', { name: 'Details' }))
    await within(row).findByText(/Du hast keinen Zugang/)
    expect(details(mocked.calls)).toHaveLength(1)
    // What the integration switch itself sends to every active person.
    invalidateFor(queryClient, { type: 'access.changed' } as LiveEvent)
    await waitFor(() => expect(mocked.find('GET', '/api/pages/page-1/drive-links')).toHaveLength(2))
    expect(details(mocked.calls)).toHaveLength(1)
  })

  test('R7-2: after a conflict is reloaded, a switch someone else set can be set back', async () => {
    const stored = {
      drive_enabled: false,
      mail_enabled: false,
      obsidian_enabled: false,
      version: 3,
    }
    let round = 0
    mockApi({
      ...shellRoutes(makeMe(['drive.manage', 'mail.manage'])),
      'GET /api/admin/drive/oauth-clients': page([]),
      'GET /api/admin/drive-accounts': page([]),
      'GET /api/spaces': page([]),
      'GET /api/admin/integration-settings': () =>
        round === 0 ? stored : { ...stored, mail_enabled: true, version: 5 },
      'PUT /api/admin/integration-settings': () => {
        round++
        return apiError(409, 'integrations.settings_version_conflict')
      },
    })
    const { user } = await renderApp('/admin/integrations')
    const switches = await screen.findByRole('form', { name: 'Schalter' })
    await user.click(within(switches).getByRole('checkbox', { name: /Google Drive/ }))
    await user.click(within(switches).getByRole('button', { name: 'Speichern' }))
    await user.click(
      await within(switches).findByRole('button', { name: 'Aktuelle Fassung laden' }),
    )
    const mail = within(switches).getByRole('checkbox', { name: /E-Mail/ })
    await waitFor(() => expect(mail).toBeChecked())
    // Someone else switched mail on meanwhile; she wants it off again.
    await user.click(mail)
    expect(mail).not.toBeChecked()
  })

  test('R7-3: a folder that cannot be walked into is no button that does nothing', async () => {
    const folder = (n: number) => makeDriveItem({ id: `d${n}`, kind: 'folder', name: `Ebene ${n}` })
    let depth = 0
    mockApi({
      'GET /api/auth/me': makeMe([]),
      'GET /api/drive/links/:id/children': () => ({
        items: [folder(++depth)],
        next_cursor: null,
        truncated: false,
      }),
    })
    const { user } = await renderWithRouter(
      <FolderBrowser link={makeDriveLink({ kind: 'folder', title: 'Akten' })} />,
    )
    for (let n = 1; n <= 5; n++)
      await user.click(await screen.findByRole('button', { name: `Ebene ${n}` }))
    // Five folders down (the server's `MAX_PATH`): the sixth is listed, not walked into.
    await screen.findByText('Ebene 6')
    expect(screen.queryByRole('button', { name: 'Ebene 6' })).toBeNull()
  })

  test('R7-4: a linked PDF says in words that it cannot be taken over yet', async () => {
    mockApi({
      'GET /api/auth/me': makeMe([]),
      'GET /api/spaces': page([makeSpace({ id: 'space-1', my_role: 'editor' })]),
      'GET /api/pages/:id/drive-links': page([makeDriveLink({ mime: 'application/pdf' })]),
    })
    const { user } = await renderWithRouter(
      <DriveLinks target={pageTarget('page-1', 'space-1')} role="editor" editable />,
    )
    const row = await screen.findByRole('listitem', { name: 'Angebot 2027' })
    await user.click(within(row).getByRole('button', { name: 'Als Seite übernehmen' }))
    expect(
      await screen.findByText('Diese Art von Datei lässt sich nicht als Seite übernehmen.'),
    ).toBeInTheDocument()
  })
})
