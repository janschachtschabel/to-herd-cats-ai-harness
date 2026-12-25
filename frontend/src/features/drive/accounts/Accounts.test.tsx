import { screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, test, vi } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeDriveAccount } from '@/test/drive'
import { renderWithRouter } from '@/test/withRouter'
import type { Permission, Space } from '@/lib/api'
import { DriveAccounts } from './DriveAccounts'
import { SpaceDriveAccount } from './SpaceDriveAccount'

const CONSENT = 'https://accounts.google.com/o/oauth2/v2/auth?drive=1'

function api(extra: Record<string, unknown> = {}, permissions: Permission[] = ['drive.connect']) {
  return mockApi({
    'GET /api/auth/me': makeMe(permissions),
    'GET /api/spaces': page([]),
    'GET /api/drive/accounts': page([]),
    'GET /api/drive/apps': page([{ id: 'app-1', name: 'Drive der Firma' }]),
    ...extra,
  })
}

afterEach(() => vi.unstubAllGlobals())

describe('my Drive connections', () => {
  test('without drive.connect and with none, a person sees nothing of it', async () => {
    const mocked = api({}, [])
    await renderWithRouter(<DriveAccounts />)
    await waitFor(() => expect(mocked.find('GET', '/api/drive/accounts')).toHaveLength(1))
    expect(screen.queryByRole('heading', { name: 'Google Drive' })).toBeNull()
  })

  test('who may switch Drive on is told that it is off (P4)', async () => {
    const mocked = api({}, ['drive.manage'])
    await renderWithRouter(<DriveAccounts />)
    expect(await screen.findByRole('heading', { name: 'Google Drive' })).toBeInTheDocument()
    expect(screen.getByText(/in dieser Installation ausgeschaltet/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Mit Google Drive verbinden' })).toBeNull()
    expect(mocked.find('GET', '/api/drive/apps')).toHaveLength(0)
  })

  test('kept while Drive is off, a connection can still be let go, never connected again', async () => {
    api(
      {
        'GET /api/drive/accounts': page([
          makeDriveAccount({ state: 'paused', pause_code: 'switch_off' }),
        ]),
      },
      [],
    )
    await renderWithRouter(<DriveAccounts />)
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    expect(
      screen.getByText(
        'Google Drive ist in dieser Installation ausgeschaltet. Bestehende Verbindungen ruhen.',
      ),
    ).toBeInTheDocument()
    expect(
      within(row).getByText('Pausiert, solange Google Drive ausgeschaltet ist'),
    ).toBeInTheDocument()
    expect(within(row).queryByRole('button', { name: 'Neu verbinden' })).toBeNull()
    expect(within(row).getByRole('button', { name: 'Trennen' })).toBeInTheDocument()
  })

  test('a guest whose connection is not paused by the switch is not told Drive is off (R7-5)', async () => {
    api({ 'GET /api/drive/accounts': page([makeDriveAccount({ state: 'active' })]) }, [])
    await renderWithRouter(<DriveAccounts />)
    await screen.findByRole('listitem', { name: 'Arbeit' })
    expect(
      screen.getByText(
        'Eine neue Drive-Verbindung kannst du nicht anlegen; deine bestehenden kannst du lösen.',
      ),
    ).toBeInTheDocument()
    expect(screen.queryByText(/in dieser Installation ausgeschaltet/)).toBeNull()
  })

  test('connecting goes to Google’s consent and remembers where she came from', async () => {
    const assign = vi.fn()
    vi.stubGlobal('location', { ...window.location, assign, pathname: '/profile' })
    const mocked = api({
      'POST /api/drive/accounts': {
        account: makeDriveAccount({ state: 'needs_reconnect' }),
        authorization_url: CONSENT,
      },
    })
    const { user } = await renderWithRouter(<DriveAccounts />)
    await user.click(await screen.findByRole('button', { name: 'Mit Google Drive verbinden' }))
    await waitFor(() => expect(assign).toHaveBeenCalledWith(CONSENT))
    expect(mocked.find('POST', '/api/drive/accounts')[0]!.body).toEqual({
      oauth_client_id: 'app-1',
    })
    expect(sessionStorage.getItem('herd.drive.return')).toBe('/profile')
  })

  test('„Neu verbinden“ asks the consent again at the connection’s version', async () => {
    const assign = vi.fn()
    vi.stubGlobal('location', { ...window.location, assign })
    const mocked = api({
      'GET /api/drive/accounts': page([
        makeDriveAccount({
          state: 'needs_reconnect',
          last_code: 'google.not_authorized',
          version: 4,
        }),
      ]),
      'POST /api/drive/accounts/:id/reconnect': {
        account: makeDriveAccount({ state: 'needs_reconnect' }),
        authorization_url: CONSENT,
      },
    })
    const { user } = await renderWithRouter(<DriveAccounts />)
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    expect(
      within(row).getByText('Google nimmt den Zugang nicht mehr an. Bitte neu verbinden.'),
    ).toBeInTheDocument()
    await user.click(within(row).getByRole('button', { name: 'Neu verbinden' }))
    await waitFor(() => expect(assign).toHaveBeenCalledWith(CONSENT))
    expect(mocked.find('POST', '/api/drive/accounts/acc-1/reconnect')[0]!.body).toEqual({
      version: 4,
      oauth_client_id: null,
    })
  })

  test('a connection whose access is gone asks which app to connect again through', async () => {
    const mocked = api({
      'GET /api/drive/accounts': page([makeDriveAccount({ state: 'needs_reconnect' })]),
      'POST /api/drive/accounts/:id/reconnect': apiError(422, 'drive.app_required'),
    })
    const { user } = await renderWithRouter(<DriveAccounts />)
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    await user.click(within(row).getByRole('button', { name: 'Neu verbinden' }))
    expect(await within(row).findByLabelText('Google-App')).toBeInTheDocument()
    expect(mocked.find('POST', '/api/drive/accounts/acc-1/reconnect')).toHaveLength(1)
  })
})

describe('a space’s Drive connection', () => {
  const team: Space = makeSpace({ id: 'space-1', kind: 'team', my_role: 'moderator' })

  function spaceApi(
    extra: Record<string, unknown> = {},
    permissions: Permission[] = ['drive.connect'],
  ) {
    return api(
      {
        'GET /api/spaces/:id/drive-account': apiError(404, 'drive.account_not_found'),
        'GET /api/spaces/:id/drive-links': page([]),
        ...extra,
      },
      permissions,
    )
  }

  test('it says who sees what through it before anyone connects it', async () => {
    spaceApi()
    await renderWithRouter(<SpaceDriveAccount space={team} />)
    expect(
      await screen.findByText(
        /wer den Bereich lesen darf, sieht Dateien, die über sie angehängt wurden/,
      ),
    ).toBeInTheDocument()
    expect(screen.getByText('Dieser Bereich hat keine Drive-Verbindung.')).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'Bereich mit Google Drive verbinden' }),
    ).toBeInTheDocument()
  })

  test('a reader sees the connection, never a control of it', async () => {
    spaceApi({
      'GET /api/spaces/:id/drive-account': makeDriveAccount({
        id: 'acc-space',
        label: 'Team-Ablage',
        ownership: 'space',
        space_id: 'space-1',
        state: 'needs_reconnect',
      }),
    })
    await renderWithRouter(<SpaceDriveAccount space={{ ...team, my_role: 'viewer' }} />)
    const row = await screen.findByRole('listitem', { name: 'Team-Ablage' })
    expect(within(row).getByText('Muss neu verbunden werden')).toBeInTheDocument()
    expect(within(row).queryByRole('button')).toBeNull()
  })

  test('a personal space has none, and nothing is asked', async () => {
    const mocked = spaceApi()
    await renderWithRouter(<SpaceDriveAccount space={{ ...team, kind: 'personal' }} />)
    await waitFor(() => expect(mocked.find('GET', '/api/auth/me')).toHaveLength(1))
    expect(screen.queryByText('Google Drive des Bereichs')).toBeNull()
    expect(mocked.find('GET', '/api/spaces/space-1/drive-account')).toHaveLength(0)
  })
})
