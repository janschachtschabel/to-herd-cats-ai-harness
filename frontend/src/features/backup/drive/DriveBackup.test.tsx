import { screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest'
import { resetMaintenance } from '@/features/shared/maintenance'
import { ADMIN_PERMISSIONS, apiError, makeMe, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'
import type { BackupDrive, Copying } from './queries'

const ARCHIVE = 'herd-20261225T030000Z-1.3.0.tar'
const KEY = 'ABCD-EFGH-JKMN-PQRS'
const APP = {
  id: '00000000-0000-7000-8000-0000000d0001',
  client_id: 'client.apps.googleusercontent.com',
  callback_url: 'https://herd.example/api/ai/oauth/x/callback',
  version: 3,
}

const copying = (over: Partial<Copying> = {}): Copying => ({
  connected: true,
  state: 'active',
  keep: 7,
  key_id: '0011',
  key_readable: true,
  key_saved_at: '2026-12-25T10:00:00Z',
  archive: ARCHIVE,
  copied_at: '2026-12-25T03:05:00Z',
  copied_bytes: 2048,
  doing: null,
  done_bytes: 0,
  total_bytes: 0,
  next_at: '2099-01-01T00:00:00Z',
  failures: 0,
  last_code: null,
  fetch_name: null,
  fetch_code: null,
  version: 5,
  ...over,
})

const drive = (over: Partial<BackupDrive> = {}): BackupDrive => ({
  problem: null,
  app: APP,
  copying: copying(),
  ...over,
})

async function open(state: BackupDrive, more: Record<string, unknown> = {}, path = '') {
  const api = mockApi({
    'GET /api/auth/me': makeMe([...ADMIN_PERMISSIONS, 'backup.manage']),
    'GET /api/spaces': page([]),
    'GET /api/backups': page([]),
    'GET /api/backups/archives': page([]),
    'GET /api/backups/restore': { attempt: null },
    'GET /api/admin/demo': apiError(404, 'backup.not_found'),
    'GET /api/backups/drive': state,
    ...more,
  })
  const view = await renderApp(`/admin/backup${path}`)
  const section = await screen.findByRole('region', { name: 'Kopien in Google Drive' })
  await within(section).findByRole('heading', { name: 'Google-App' })
  return { api, ...view, section: within(section) }
}

beforeEach(() => resetMaintenance())
afterEach(() => vi.unstubAllGlobals())

describe('copies of the backups in Google Drive', () => {
  test('without an app only entering one is offered, and both fields are asked', async () => {
    const { section, user, api } = await open(drive({ app: null, copying: null }), {
      'POST /api/backups/drive/app': drive({ copying: null }),
    })
    expect(section.queryByRole('button', { name: /verbinden/ })).toBeNull()
    await user.click(section.getByRole('button', { name: 'Google-App eintragen …' }))
    const dialog = within(await screen.findByRole('dialog'))
    await user.click(dialog.getByRole('button', { name: 'Eintragen' }))
    expect(await dialog.findAllByText('Bitte ausfüllen.')).toHaveLength(2)
    await user.type(dialog.getByLabelText('Client-ID'), ' my-client ')
    await user.type(dialog.getByLabelText('Client-Secret'), 'very-secret')
    await user.click(dialog.getByRole('button', { name: 'Eintragen' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.find('POST', '/api/backups/drive/app').at(-1)?.body).toEqual({
      client_id: 'my-client',
      client_secret: 'very-secret',
    })
  })

  test('what stands in the way is said and connecting is not offered', async () => {
    const { section } = await open(drive({ problem: 'backup_drive.no_directory', copying: null }))
    expect(section.getByText(/kein beschreibbares Sicherungsverzeichnis/)).toBeInTheDocument()
    expect(section.getByRole('button', { name: 'Mit Google verbinden' })).toBeDisabled()
  })

  test('the outcome of the consent is said once and leaves the address', async () => {
    const { section, router } = await open(drive(), {}, '?status=connected')
    expect(section.getByText(/Google ist verbunden/)).toBeInTheDocument()
    await waitFor(() => expect(router.state.location.searchStr).toBe(''))
    expect(section.getByText(/Google ist verbunden/)).toBeInTheDocument()
  })

  test('the last copy, a failure in words and the next attempt', async () => {
    const { section } = await open(
      drive({ copying: copying({ last_code: 'backup_drive.drive_full', failures: 2 }) }),
    )
    expect(section.getByText(/Zuletzt kopiert: herd-20261225/)).toBeInTheDocument()
    expect(section.getByText(/kein Platz mehr/)).toBeInTheDocument()
    expect(section.getByText(/Nächster Versuch/)).toBeInTheDocument()
  })

  test('the recovery key is shown on a press only, then confirmed as kept', async () => {
    const { section, user, api } = await open(drive({ copying: copying({ key_saved_at: null }) }), {
      'POST /api/backups/drive/key': { key: KEY },
      'POST /api/backups/drive/key/saved': drive(),
    })
    expect(section.getByText(/öffnet ohne ihn niemand/)).toBeInTheDocument()
    await user.click(section.getByRole('button', { name: 'Schlüssel ansehen …' }))
    const dialog = within(await screen.findByRole('dialog'))
    expect(dialog.queryByText(KEY)).toBeNull()
    expect(dialog.queryByRole('button', { name: 'Ich habe ihn aufbewahrt' })).toBeNull()
    await user.click(dialog.getByRole('button', { name: 'Schlüssel anzeigen' }))
    expect(await dialog.findByText(KEY)).toBeInTheDocument()
    await user.click(dialog.getByRole('button', { name: 'Ich habe ihn aufbewahrt' }))
    await waitFor(() => expect(screen.queryByText(KEY)).toBeNull())
    expect(api.find('POST', '/api/backups/drive/key/saved')).toHaveLength(1)
  })

  test('a key that cannot be read is replaced only after a question, at its version', async () => {
    const { section, user, api } = await open(
      drive({ copying: copying({ connected: false, key_readable: false }) }),
      { 'POST /api/backups/drive/key/new': drive() },
    )
    expect(section.getByRole('button', { name: 'Mit Google verbinden' })).toBeDisabled()
    await user.click(section.getByRole('button', { name: 'Neuen Schlüssel erzeugen …' }))
    const dialog = within(await screen.findByRole('alertdialog'))
    expect(dialog.getByText(/öffnet weiterhin nur der alte Schlüssel/)).toBeInTheDocument()
    await user.click(dialog.getByRole('button', { name: 'Neuen Schlüssel erzeugen' }))
    await waitFor(() =>
      expect(api.find('POST', '/api/backups/drive/key/new').at(-1)?.body).toEqual({ version: 5 }),
    )
  })

  test('the number of copies is checked and saved at the version it was read at', async () => {
    const { section, user, api } = await open(drive(), {
      'PUT /api/backups/drive/settings': drive({ copying: copying({ keep: 14, version: 6 }) }),
    })
    const field = section.getByLabelText('Aufbewahrte Kopien')
    await user.clear(field)
    await user.type(field, '91')
    expect(section.getByText('Bitte eine Zahl von 1 bis 90.')).toBeInTheDocument()
    expect(section.getByRole('button', { name: 'Speichern' })).toBeDisabled()
    await user.clear(field)
    await user.type(field, '14')
    await user.click(section.getByRole('button', { name: 'Speichern' }))
    await waitFor(() =>
      expect(api.find('PUT', '/api/backups/drive/settings').at(-1)?.body).toEqual({
        keep: 14,
        version: 5,
      }),
    )
  })

  test('Google is asked for the copies on a press; another key is asked for', async () => {
    const copies = [
      {
        id: 'own1',
        archive: ARCHIVE,
        bytes: 10,
        created_at: '2026-12-25T03:00:00Z',
        own_key: true,
      },
      {
        id: 'old1',
        archive: 'herd-20261201T030000Z-1.2.0.tar',
        bytes: 10,
        created_at: '2026-12-01T03:00:00Z',
        own_key: false,
      },
    ]
    const { section, user, api } = await open(drive(), {
      'GET /api/backups/drive/copies': { items: copies },
      'POST /api/backups/drive/fetch': drive(),
    })
    expect(api.find('GET', '/api/backups/drive/copies')).toHaveLength(0)
    await user.click(section.getByRole('button', { name: 'Kopien anzeigen' }))
    await user.click(await section.findByRole('button', { name: `${ARCHIVE} zurückholen` }))
    await waitFor(() =>
      expect(api.find('POST', '/api/backups/drive/fetch').at(-1)?.body).toEqual({ id: 'own1' }),
    )
    await user.click(section.getByRole('button', { name: /1\.2\.0\.tar zurückholen/ }))
    const dialog = within(await screen.findByRole('dialog'))
    await user.type(dialog.getByLabelText('Wiederherstellungsschlüssel'), KEY)
    await user.click(dialog.getByRole('button', { name: 'Zurückholen' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.find('POST', '/api/backups/drive/fetch')).toHaveLength(2)
  })

  test('a copy that came back while the page was open is said', async () => {
    let state = drive({ copying: copying({ fetch_name: ARCHIVE }) })
    const { section, queryClient } = await open(drive(), { 'GET /api/backups/drive': () => state })
    expect(section.getByText(`${ARCHIVE} wird gleich zurückgeholt.`)).toBeInTheDocument()
    state = drive()
    await queryClient.invalidateQueries({ queryKey: ['backups', 'drive'] })
    expect(await section.findByText(/ist zurückgeholt und geprüft/)).toBeInTheDocument()
  })

  test('letting go says the copies stay, and goes at the version', async () => {
    const { section, user, api } = await open(drive(), {
      'DELETE /api/backups/drive/connect': null,
    })
    expect(section.queryByRole('button', { name: 'Google-App entfernen …' })).toBeNull()
    await user.click(section.getByRole('button', { name: 'Trennen …' }))
    const dialog = within(await screen.findByRole('alertdialog'))
    expect(dialog.getByText(/Kopien in Google Drive und der/)).toBeInTheDocument()
    await user.click(dialog.getByRole('button', { name: 'Trennen' }))
    await waitFor(() => expect(api.find('DELETE', '/api/backups/drive/connect')).toHaveLength(1))
  })

  test('after a restore nothing is said to have failed', async () => {
    const { section } = await open(
      drive({ copying: copying({ state: 'needs_reconnect', last_code: 'backup_drive.restored' }) }),
    )
    expect(section.getByText(/^Eine Sicherung wurde in diese Installation/)).toBeInTheDocument()
    expect(section.queryByText(/gescheitert/)).toBeNull()
  })

  test('a client secret nobody can read is entered anew while connected', async () => {
    const problem = 'backup_drive.app_secret_unreadable'
    const { section, user, api } = await open(
      drive({ problem, copying: copying({ state: 'needs_reconnect' }) }),
      { 'PATCH /api/backups/drive/app': drive() },
    )
    expect(section.getByText(/Das Client-Secret der Google-App lässt sich/)).toBeInTheDocument()
    expect(section.getByRole('button', { name: 'Neu verbinden' })).toBeDisabled()
    await user.click(section.getByRole('button', { name: 'Client-Secret ändern …' }))
    const dialog = within(await screen.findByRole('dialog'))
    await user.click(dialog.getByRole('button', { name: 'Speichern' }))
    expect(dialog.getByText('Bitte ausfüllen.')).toBeInTheDocument()
    await user.type(dialog.getByLabelText('Client-Secret'), ' the-secret ')
    await user.click(dialog.getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.find('PATCH', '/api/backups/drive/app').at(-1)?.body).toEqual({
      client_secret: 'the-secret',
      version: APP.version,
    })
  })
})
