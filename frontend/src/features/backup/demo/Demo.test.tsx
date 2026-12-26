import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { resetMaintenance } from '@/features/shared/maintenance'
import type { Permission } from '@/lib/api'
import { ADMIN_PERMISSIONS, apiError, makeMe, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'
import type { Demo, DemoLoad } from './queries'

const OWNER: Permission[] = [...ADMIN_PERMISSIONS, 'backup.manage']
const ARCHIVE = 'herd-20261217T090000Z-1.0.0.tar'
const PASSWORD = 'Kranich-Moewe-Faehre-71'
const PEOPLE = [
  {
    id: '00000000-0000-7000-8000-0000000d0001',
    name: 'Anna Nord',
    email: 'anna.nord@demo.example',
    active: true,
  },
  {
    id: '00000000-0000-7000-8000-0000000d0002',
    name: 'Ben Berg',
    email: 'ben.berg@demo.example',
    active: true,
  },
  {
    id: '00000000-0000-7000-8000-0000000d0003',
    name: 'Clara Klein',
    email: 'clara.klein@demo.example',
    active: true,
  },
]

function makeLoad(overrides: Partial<DemoLoad> = {}): DemoLoad {
  return {
    state: 'running',
    step: 'tickets',
    started_at: '2026-12-17T09:00:00Z',
    finished_at: null,
    error_code: null,
    archive: null,
    agents: null,
    requested_by: { id: '00000000-0000-7000-8000-000000000001', name: 'Olga Owner' },
    ...overrides,
  }
}

function makeDemo(overrides: Partial<Demo> = {}): Demo {
  return { enabled: true, fresh: true, backup_possible: true, load: null, people: [], ...overrides }
}

const routes = (demo: object) => ({
  'GET /api/auth/me': makeMe(OWNER),
  'GET /api/spaces': page([]),
  'GET /api/backups': page([]),
  'GET /api/backups/archives': page([]),
  'GET /api/backups/restore': { attempt: null },
  'GET /api/admin/demo': demo,
})

beforeEach(() => resetMaintenance())

async function openDialog(demo: object, more: Record<string, object> = {}) {
  const api = mockApi({ ...routes(demo), ...more })
  const view = await renderApp('/admin/backup')
  await view.user.click(await screen.findByRole('button', { name: 'Demo-Daten laden …' }))
  return { api, ...view, dialog: await screen.findByRole('dialog') }
}

describe('demo data in the backup page', () => {
  test('the section is absent when the API answers 404', async () => {
    mockApi(routes(apiError(404, 'backup.not_found')))
    await renderApp('/admin/backup')
    expect(await screen.findByRole('heading', { name: 'Sicherungen' })).toBeInTheDocument()
    await waitFor(() => expect(screen.queryByText('Lädt …')).toBeNull())
    expect(screen.queryByRole('heading', { name: 'Demo-Daten' })).not.toBeInTheDocument()
  })

  test('a fresh installation asks only for the password', async () => {
    const { dialog, user, api } = await openDialog(makeDemo())
    const field = within(dialog).getByLabelText('Passwort der Demo-Personen')
    expect(field).toHaveAttribute('type', 'password')
    expect(field).toHaveAttribute('autocomplete', 'new-password')
    expect(field).toHaveValue('')
    expect(field).toHaveAccessibleDescription(/Passwortregeln/)
    expect(within(dialog).queryByLabelText(/demo\.example/)).not.toBeInTheDocument()
    expect(within(dialog).getByText(/noch leer/)).toBeInTheDocument()
    // A backup directory means a backup comes first, fresh or not.
    expect(within(dialog).getByText(/Vorher wird die Installation gesichert/)).toBeInTheDocument()
    await user.type(field, PASSWORD)
    await user.click(within(dialog).getByRole('button', { name: 'Demo-Daten laden' }))
    await waitFor(() => expect(api.find('POST', '/api/admin/demo')).toHaveLength(1))
    expect(api.find('POST', '/api/admin/demo')[0]?.body).toEqual({
      people_password: PASSWORD,
      language: 'de',
    })
  })

  test('fresh without a backup directory says there is no way back', async () => {
    const { dialog } = await openDialog(makeDemo({ backup_possible: false }))
    expect(
      within(dialog).getByText(/lassen sich deshalb nicht in einem Schritt wieder entfernen/),
    ).toBeInTheDocument()
    expect(within(dialog).queryByText(/Vorher wird die Installation gesichert/)).toBeNull()
  })

  test('a living installation asks for the typed word and says a backup comes first', async () => {
    const { dialog, user, api } = await openDialog(makeDemo({ fresh: false }))
    const submit = within(dialog).getByRole('button', { name: 'Demo-Daten laden' })
    expect(within(dialog).getByText(/Vorher wird die Installation gesichert/)).toBeInTheDocument()
    await user.type(within(dialog).getByLabelText('Passwort der Demo-Personen'), PASSWORD)
    const word = within(dialog).getByLabelText(/Zur Bestätigung demo\.example eintippen/)
    expect(word).toHaveAccessibleDescription(/schon Inhalte/)
    expect(submit).toBeDisabled()
    await user.type(word, 'demo.exampl')
    expect(submit).toBeDisabled()
    await user.type(word, 'e')
    expect(submit).toBeEnabled()
    await user.click(submit)
    await waitFor(() => expect(api.find('POST', '/api/admin/demo')).toHaveLength(1))
    expect(api.find('POST', '/api/admin/demo')[0]?.body).toEqual({
      people_password: PASSWORD,
      language: 'de',
      confirm: 'demo.example',
    })
  })

  test('a living installation without a backup directory cannot load', async () => {
    const { dialog } = await openDialog(makeDemo({ fresh: false, backup_possible: false }))
    expect(within(dialog).getByText(/HERD_BACKUP_DIR/)).toBeInTheDocument()
    expect(within(dialog).getByRole('button', { name: 'Demo-Daten laden' })).toBeDisabled()
  })

  test('the dialog says what is made and what is not', async () => {
    const { dialog } = await openDialog(makeDemo())
    for (const text of [/anna\.nord@demo\.example/, /„Team Nord“/, /Seiten/, /Tickets/, /Kalender/])
      expect(within(dialog).getAllByText(text).length).toBeGreaterThan(0)
    expect(
      within(dialog).getByText(/Es wird nichts nach außen gesendet, kein Agent beginnt/),
    ).toBeInTheDocument()
  })

  test('the language is the profile’s until another is chosen', async () => {
    const { dialog, user, api } = await openDialog(makeDemo(), {
      'GET /api/auth/me': makeMe(OWNER, { locale: 'de' }),
    })
    const language = within(dialog).getByLabelText('Sprache der Demo-Daten')
    expect(language).toHaveValue('de')
    await user.selectOptions(language, 'English')
    expect(within(dialog).getByText(/„Team North“/)).toBeInTheDocument()
    await user.type(within(dialog).getByLabelText('Passwort der Demo-Personen'), PASSWORD)
    await user.click(within(dialog).getByRole('button', { name: 'Demo-Daten laden' }))
    await waitFor(() => expect(api.find('POST', '/api/admin/demo')).toHaveLength(1))
    expect(api.find('POST', '/api/admin/demo')[0]?.body).toMatchObject({ language: 'en' })
  })

  test('a refused password is worded with its rule and the input stays out of the page', async () => {
    const { dialog, user } = await openDialog(makeDemo(), {
      'POST /api/admin/demo': apiError(422, 'demo.password_invalid', 'x', {
        reason: 'auth.password_common',
      }),
    })
    await user.type(within(dialog).getByLabelText('Passwort der Demo-Personen'), 'password1234')
    await user.click(within(dialog).getByRole('button', { name: 'Demo-Daten laden' }))
    expect(await within(dialog).findByText(/aus Datenlecks bekannt/)).toBeInTheDocument()
    expect(document.body.textContent).not.toContain('password1234')
  })

  test('a 409 demo.running reloads the state and closes the dialog', async () => {
    let demo = makeDemo()
    const api = mockApi({
      ...routes(() => demo),
      'POST /api/admin/demo': () => {
        demo = makeDemo({ load: makeLoad() })
        return apiError(409, 'demo.running')
      },
    })
    const { user } = await renderApp('/admin/backup')
    await user.click(await screen.findByRole('button', { name: 'Demo-Daten laden …' }))
    const dialog = await screen.findByRole('dialog')
    await user.type(within(dialog).getByLabelText('Passwort der Demo-Personen'), PASSWORD)
    await user.click(within(dialog).getByRole('button', { name: 'Demo-Daten laden' }))
    expect(await screen.findByText(/Schritt: Tickets/)).toBeInTheDocument()
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.find('GET', '/api/admin/demo').length).toBeGreaterThan(1)
  })

  test('after the start the focus goes to the section heading', async () => {
    let demo = makeDemo()
    mockApi({
      ...routes(() => demo),
      'POST /api/admin/demo': () => {
        demo = makeDemo({ load: makeLoad({ step: 'people' }) })
        return { status: 202, body: demo.load }
      },
    })
    const { user } = await renderApp('/admin/backup')
    await user.click(await screen.findByRole('button', { name: 'Demo-Daten laden …' }))
    const dialog = await screen.findByRole('dialog')
    await user.type(within(dialog).getByLabelText('Passwort der Demo-Personen'), PASSWORD)
    await user.click(within(dialog).getByRole('button', { name: 'Demo-Daten laden' }))
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Demo-Daten' })).toHaveFocus())
  })

  test('the section names no space, as its name follows the language chosen on loading', async () => {
    mockApi(routes(makeDemo({ load: makeLoad({ state: 'done', agents: 'made' }) })))
    await renderApp('/admin/backup')
    expect(await screen.findByText(/Hilda und Otto/)).toBeInTheDocument()
    expect(screen.queryByText(/Team (Nord|North)/)).toBeNull()
  })

  test('while it runs the step is named and nothing can be started', async () => {
    mockApi(routes(makeDemo({ load: makeLoad() })))
    await renderApp('/admin/backup')
    const status = await screen.findByText(/Schritt: Tickets/)
    expect(status.closest('[role="status"]')).not.toBeNull()
    expect(screen.queryByRole('button', { name: 'Demo-Daten laden …' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Demo-Personen sperren' })).not.toBeInTheDocument()
  })

  test('done shows the three accounts, the lock button and the way back', async () => {
    const done = makeLoad({
      state: 'done',
      step: 'agents',
      finished_at: '2026-12-17T09:04:00Z',
      archive: ARCHIVE,
      agents: 'skipped',
    })
    let demo = makeDemo({ fresh: false, load: done, people: PEOPLE })
    const api = mockApi({
      ...routes(() => demo),
      'POST /api/admin/demo/lock-people': () => {
        demo = { ...demo, people: PEOPLE.map((p) => ({ ...p, active: false })) }
        return demo
      },
    })
    const { user } = await renderApp('/admin/backup')
    expect(await screen.findByText(/Diese Installation enthält Demo-Daten/)).toBeInTheDocument()
    for (const person of PEOPLE) expect(screen.getByText(person.email)).toBeInTheDocument()
    expect(screen.getByText(/Agenten übersprungen/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Demo-Daten laden …' })).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Stand vor den Demo-Daten einspielen …' }))
    const replace = await screen.findByRole('dialog')
    expect(within(replace).getByText(new RegExp(ARCHIVE))).toBeInTheDocument()
    await user.click(within(replace).getByRole('button', { name: 'Abbrechen' }))

    await user.click(screen.getByRole('button', { name: 'Demo-Personen sperren' }))
    await waitFor(() => expect(api.find('POST', '/api/admin/demo/lock-people')).toHaveLength(1))
    expect(await screen.findAllByText('gesperrt')).toHaveLength(3)
    expect(screen.queryByRole('button', { name: 'Demo-Personen sperren' })).not.toBeInTheDocument()
  })

  test('failed shows the code in words, the step and the way back', async () => {
    const failed = makeLoad({
      state: 'failed',
      step: 'messaging',
      finished_at: '2026-12-17T09:02:00Z',
      error_code: 'demo.worker_missing',
      archive: ARCHIVE,
    })
    mockApi(routes(makeDemo({ fresh: false, load: failed, people: PEOPLE })))
    await renderApp('/admin/backup')
    expect(await screen.findByText(/beim Schritt „Nachrichten“ abgebrochen/)).toBeInTheDocument()
    expect(screen.getByText(/Läuft der Hintergrunddienst\?/)).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'Stand vor den Demo-Daten einspielen …' }),
    ).toBeInTheDocument()
    // Its people exist: a new load would only be refused (`demo.exists`).
    expect(screen.queryByRole('button', { name: 'Demo-Daten laden …' })).not.toBeInTheDocument()
  })

  test('interrupted says so, and with no demo person left a new load may start', async () => {
    const interrupted = makeLoad({ state: 'interrupted', error_code: 'demo.interrupted' })
    mockApi(routes(makeDemo({ fresh: false, load: interrupted })))
    await renderApp('/admin/backup')
    expect(await screen.findByText(/wurde unterbrochen/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Demo-Daten laden …' })).toBeInTheDocument()
  })

  test('the backup before restored is a neutral note, never the red interruption', async () => {
    // Review RM-9: the archive made before the load holds its row at `backup`.
    const restored = makeLoad({ state: 'restored', step: 'backup', archive: 'herd-a.tar' })
    mockApi(routes(makeDemo({ fresh: false, load: restored })))
    await renderApp('/admin/backup')
    const note = await screen.findByText(/Stand vor den Demo-Daten wiederhergestellt/)
    expect(note.closest('[role="alert"]')).toBeNull()
    expect(screen.queryByText(/wurde unterbrochen/)).not.toBeInTheDocument()
    expect(
      screen.queryByRole('button', { name: 'Stand vor den Demo-Daten einspielen …' }),
    ).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Demo-Daten laden …' })).toBeInTheDocument()
  })
})
