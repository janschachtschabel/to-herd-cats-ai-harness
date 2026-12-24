import { screen, waitFor, within } from '@testing-library/react'
import type { UserEvent } from '@testing-library/user-event'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, mockApi, type Call } from '@/test/api'
import { renderApp } from '@/test/render'

const CODE = 'ABCDE-FGHIJ-KLMNO-PQRST'
const signedOut = apiError(401, 'auth.required')

/** The wizard open, nobody signed in; `routes` add to or replace these. */
function open(routes: Record<string, unknown> = {}) {
  let me: unknown = signedOut
  const owner = makeMe(['backup.manage', 'user.manage'], { name: 'Olga Ober' })
  return mockApi({
    'GET /api/auth/me': () => me,
    'GET /api/setup/status': { open: true },
    'POST /api/setup/code': { status: 204 },
    'POST /api/setup': () => {
      me = owner
      return { status: 201, body: owner }
    },
    ...(routes as Record<string, object>),
  })
}

async function throughCode(user: UserEvent, code = CODE) {
  await user.type(await screen.findByLabelText('Einrichtungscode'), code)
  await user.click(screen.getByRole('button', { name: 'Weiter' }))
}

async function throughAccount(user: UserEvent, password = 'Hafenkran-Morgenrot-17') {
  await screen.findByRole('heading', { name: 'Organisation und Konto', level: 2 })
  await user.type(screen.getByLabelText('Name der Organisation'), 'Hafenwerk eG')
  await user.type(screen.getByLabelText('Dein Name'), 'Olga Ober')
  await user.type(screen.getByLabelText('E-Mail-Adresse'), 'olga@hafenwerk.example')
  await user.type(screen.getByLabelText('Passwort'), password)
  await user.selectOptions(screen.getByLabelText('Zeitzone'), 'Europe/Berlin')
  await user.click(screen.getByRole('button', { name: 'Weiter' }))
}

describe('the setup wizard', () => {
  test('shows the wizard instead of the login while the server says open', async () => {
    open()
    const { router } = await renderApp('/login')
    await waitFor(() => expect(router.state.location.pathname).toBe('/setup'))
    expect(await screen.findByRole('heading', { name: 'Einrichtung', level: 1 })).toBeVisible()
  })

  test('an installed system never shows it', async () => {
    mockApi({ 'GET /api/auth/me': signedOut, 'GET /api/setup/status': { open: false } })
    const { router } = await renderApp('/setup')
    await waitFor(() => expect(router.state.location.pathname).toBe('/login'))
    expect(await screen.findByRole('heading', { name: 'Anmelden' })).toBeVisible()
  })

  test('a status the server cannot give reads as closed', async () => {
    mockApi({
      'GET /api/auth/me': signedOut,
      'GET /api/setup/status': apiError(500, 'internal'),
    })
    const { router } = await renderApp('/setup')
    await waitFor(() => expect(router.state.location.pathname).toBe('/login'))
  })

  test('someone signed in is sent on to the spaces', async () => {
    mockApi({
      'GET /api/auth/me': makeMe([]),
      'GET /api/setup/status': { open: true },
      'GET /api/spaces': { items: [], next_cursor: null },
    })
    const { router } = await renderApp('/setup')
    await waitFor(() => expect(router.state.location.pathname).toBe('/spaces'))
  })

  test('the language choice switches every text at once', async () => {
    const api = open()
    const { user } = await renderApp('/setup')
    await user.click(await screen.findByRole('radio', { name: /English/ }))
    expect(await screen.findByRole('heading', { name: 'Setup', level: 1 })).toBeVisible()
    expect(localStorage.getItem('herd.locale')).toBe('en')
    // The guide follows the language: the English document, not the German one.
    const guide = screen.getByRole('link', { name: /server with Docker/ }).getAttribute('href')
    expect(guide).toMatch(/\/blob\/main\/docs\/DOCKER-SERVER\.md$/)
    await user.type(screen.getByLabelText('Setup code'), CODE)
    await user.click(screen.getByRole('button', { name: 'Next' }))
    await screen.findByRole('heading', { name: 'Organisation and account', level: 2 })
    await user.type(screen.getByLabelText('Name of the organisation'), 'Harbour Works')
    await user.type(screen.getByLabelText('Your name'), 'Olga Ober')
    await user.type(screen.getByLabelText('Email address'), 'olga@hafenwerk.example')
    await user.type(screen.getByLabelText('Password'), 'Hafenkran-Morgenrot-17')
    await user.click(screen.getByRole('button', { name: 'Next' }))
    await user.click(await screen.findByRole('button', { name: 'Set up' }))
    await waitFor(() => expect(api.find('POST', '/api/setup')).toHaveLength(1))
    expect(api.find('POST', '/api/setup')[0]?.body).toMatchObject({ locale: 'en' })
  })

  test('a wrong code stays on the first step and says so', async () => {
    open({ 'POST /api/setup/code': apiError(403, 'setup.code_invalid') })
    const { user } = await renderApp('/setup')
    await throughCode(user, 'falsch')
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Dieser Einrichtungscode stimmt nicht.',
    )
    expect(screen.getByRole('heading', { name: 'Sprache und Code', level: 2 })).toBeVisible()
  })

  test('an empty code is asked for and nothing is sent', async () => {
    const api = open()
    const { user } = await renderApp('/setup')
    await screen.findByLabelText('Einrichtungscode')
    await user.click(screen.getByRole('button', { name: 'Weiter' }))
    expect(screen.getByLabelText('Einrichtungscode')).toHaveAttribute('aria-invalid', 'true')
    expect(api.find('POST', '/api/setup/code')).toHaveLength(0)
  })

  test('too many tries are worded', async () => {
    open({ 'POST /api/setup/code': apiError(429, 'setup.limited') })
    const { user } = await renderApp('/setup')
    await throughCode(user)
    expect(await screen.findByRole('alert')).toHaveTextContent('Zu viele falsche Codes')
  })

  test('completing signs her in and leads on', async () => {
    const api = open()
    const { router, user } = await renderApp('/setup')
    await throughCode(user, ' abcde fghij klmno pqrst ')
    expect(api.find('POST', '/api/setup/code')[0]?.body).toEqual({
      code: ' abcde fghij klmno pqrst ',
    })
    await throughAccount(user)
    const summary = await screen.findByRole('heading', { name: 'Zusammenfassung', level: 2 })
    const card = summary.closest('section')!
    expect(within(card).getByText('Hafenwerk eG')).toBeVisible()
    expect(within(card).getByText('Europe/Berlin')).toBeVisible()
    expect(within(card).queryByText('Hafenkran-Morgenrot-17')).toBeNull()
    await user.click(screen.getByRole('button', { name: 'Einrichten' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/welcome'))
    const done = api.find('POST', '/api/setup')[0] as Call
    expect(done.body).toEqual({
      code: ' abcde fghij klmno pqrst ',
      org_name: 'Hafenwerk eG',
      name: 'Olga Ober',
      email: 'olga@hafenwerk.example',
      password: 'Hafenkran-Morgenrot-17',
      locale: 'de',
      time_zone: 'Europe/Berlin',
    })
    expect(done.headers.get('X-Requested-With')).toBe('herd')
  })

  test('the account step checks its fields before going on', async () => {
    const api = open()
    const { user } = await renderApp('/setup')
    await throughCode(user)
    await screen.findByRole('heading', { name: 'Organisation und Konto', level: 2 })
    await user.type(screen.getByLabelText('Passwort'), 'kurz')
    await user.click(screen.getByRole('button', { name: 'Weiter' }))
    expect(screen.getByLabelText('Passwort')).toHaveAccessibleDescription(
      /ein. Mindestens 10 Zeichen.$/,
    )
    expect(screen.getByLabelText('Name der Organisation')).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByRole('heading', { name: 'Organisation und Konto' })).toBeVisible()
    expect(api.find('POST', '/api/setup')).toHaveLength(0)
  })

  test('a refused account step focuses its first wrong field', async () => {
    open()
    const { user } = await renderApp('/setup')
    await throughCode(user)
    await screen.findByRole('heading', { name: 'Organisation und Konto', level: 2 })
    await user.click(screen.getByRole('button', { name: 'Weiter' }))
    expect(screen.getByLabelText('Name der Organisation')).toHaveFocus()
    await user.type(screen.getByLabelText('Name der Organisation'), 'Hafenwerk eG')
    await user.type(screen.getByLabelText('E-Mail-Adresse'), 'olga@hafenwerk.example')
    await user.click(screen.getByRole('button', { name: 'Weiter' }))
    expect(screen.getByLabelText('Dein Name')).toHaveFocus()
  })

  test('the summary keeps words whole and breaks only the address anywhere', async () => {
    open()
    const { user } = await renderApp('/setup')
    await throughCode(user)
    await throughAccount(user)
    await screen.findByRole('button', { name: 'Einrichten' })
    const name = screen.getByText('Hafenwerk eG')
    expect(name).toHaveClass('break-words')
    expect(name).not.toHaveClass('break-all')
    expect(screen.getByText('olga@hafenwerk.example')).toHaveClass('[overflow-wrap:anywhere]')
  })

  test('a refused password is said and the way back offered', async () => {
    open({ 'POST /api/setup': apiError(422, 'auth.password_common') })
    const { user } = await renderApp('/setup')
    await throughCode(user)
    await throughAccount(user)
    await user.click(await screen.findByRole('button', { name: 'Einrichten' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('aus Datenlecks bekannt')
    await user.click(screen.getByRole('button', { name: 'Zurück' }))
    expect(await screen.findByLabelText('Passwort')).toHaveValue('Hafenkran-Morgenrot-17')
  })

  test('names of blanks only stay on the account step and nothing is sent', async () => {
    const api = open()
    const { user } = await renderApp('/setup')
    await throughCode(user)
    await screen.findByRole('heading', { name: 'Organisation und Konto', level: 2 })
    await user.type(screen.getByLabelText('Name der Organisation'), '   ')
    await user.type(screen.getByLabelText('Dein Name'), '  ')
    await user.click(screen.getByRole('button', { name: 'Weiter' }))
    expect(screen.getByLabelText('Name der Organisation')).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByLabelText('Dein Name')).toHaveAttribute('aria-invalid', 'true')
    expect(api.find('POST', '/api/setup')).toHaveLength(0)
  })

  test("the server's refusal of a field is worded by its code", async () => {
    open({ 'POST /api/setup': apiError(422, 'validation_failed') })
    const { user } = await renderApp('/setup')
    await throughCode(user)
    await throughAccount(user)
    await user.click(await screen.findByRole('button', { name: 'Einrichten' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Die Eingaben sind unvollständig oder ungültig.',
    )
  })

  test.each([
    [409, 'setup.completed'],
    [404, 'setup.not_found'],
  ])('a setup someone else finished says so and offers the sign-in (%i)', async (status, code) => {
    open({ 'POST /api/setup': apiError(status, code) })
    const { router, user } = await renderApp('/setup')
    await throughCode(user)
    await throughAccount(user)
    await user.click(await screen.findByRole('button', { name: 'Einrichten' }))
    expect(
      await screen.findByRole('heading', { name: 'Die Einrichtung ist bereits abgeschlossen' }),
    ).toHaveFocus()
    await user.click(screen.getByRole('link', { name: 'Zur Anmeldung' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/login'))
  })
})
