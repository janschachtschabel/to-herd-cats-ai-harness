import { act, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { demoKey } from '@/features/backup/demo/queries'
import { setLocale } from '@/lib/i18n'
import type { Permission, Schemas } from '@/lib/api'
import { apiError, makeMe, makeSpace, makeUser, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'
import { makeTicket } from '@/test/tickets'
import { cardsFor, type WelcomeData } from './cards'

const OWNER: Permission[] = ['backup.manage', 'user.manage', 'ai.manage', 'audit.read']
const owner = makeMe(OWNER)
const freshDemo: Schemas['DemoOut'] = {
  enabled: true,
  fresh: true,
  backup_possible: true,
  load: null,
  people: [],
}
const nothing: WelcomeData = {
  people: 1,
  providers: 0,
  totp: { enabled_at: null, recovery_codes_left: 0, unavailable: null },
  connections: 0,
  archives: 0,
  demo: freshDemo,
}

const stateOf = (data: WelcomeData, name: string, me = owner) =>
  cardsFor(me, data).find((card) => card.name === name)?.state

describe('the first steps, card by card', () => {
  test('a fresh installation has every step open', () => {
    expect(cardsFor(owner, nothing).map((card) => [card.name, card.state])).toEqual([
      ['people', 'open'],
      ['signIn', 'open'],
      ['secondFactor', 'open'],
      ['ai', 'open'],
      ['backup', 'open'],
      ['demo', 'open'],
      ['documents', 'open'],
    ])
  })

  test('a card reads done from what exists', () => {
    expect(stateOf({ ...nothing, people: 2 }, 'people')).toBe('done')
    expect(stateOf({ ...nothing, providers: 1 }, 'signIn')).toBe('done')
    const totp = { ...nothing.totp!, enabled_at: '2026-12-17T10:00:00Z' }
    expect(stateOf({ ...nothing, totp }, 'secondFactor')).toBe('done')
    expect(stateOf({ ...nothing, connections: 1 }, 'ai')).toBe('done')
    expect(stateOf({ ...nothing, archives: 1 }, 'backup')).toBe('done')
    const load = { state: 'done' } as NonNullable<WelcomeData['demo']>['load']
    expect(stateOf({ ...nothing, demo: { ...freshDemo, fresh: false, load } }, 'demo')).toBe('done')
  })

  test('what cannot be done now says so', () => {
    const totp = { ...nothing.totp!, unavailable: 'no_secret_key' as const }
    expect(stateOf({ ...nothing, totp }, 'secondFactor')).toBe('unavailable')
    const blocked = { ...freshDemo, fresh: false, backup_possible: false }
    expect(stateOf({ ...nothing, demo: blocked }, 'demo')).toBe('unavailable')
  })

  test('the demo card is absent when the demo is switched off', () => {
    expect(stateOf({ ...nothing, demo: null }, 'demo')).toBeUndefined()
  })

  test('a card needs the right its page needs', () => {
    const me = makeMe(['backup.manage'])
    expect(cardsFor(me, nothing).map((card) => card.name)).toEqual([
      'secondFactor',
      'backup',
      'demo',
      'documents',
    ])
  })
})

function api(routes: Record<string, unknown> = {}) {
  return mockApi({
    'GET /api/auth/me': owner,
    'GET /api/spaces': page([]),
    'GET /api/admin/users': page([owner.user]),
    'GET /api/admin/oidc-providers': page([]),
    'GET /api/auth/me/totp': { enabled_at: null, recovery_codes_left: 0, unavailable: null },
    'GET /api/ai/connections': page([]),
    'GET /api/backups/archives': page([]),
    'GET /api/admin/demo': freshDemo,
    ...(routes as Record<string, object>),
  })
}

function card(name: string): HTMLElement {
  return screen.getByRole('heading', { level: 2, name }).closest('article')!
}

describe('the first steps page', () => {
  test('only an owner gets the page', async () => {
    mockApi({ 'GET /api/auth/me': makeMe(['user.manage']), 'GET /api/spaces': page([]) })
    await renderApp('/welcome')
    expect(await screen.findByRole('heading', { name: 'Seite nicht gefunden' })).toBeInTheDocument()
  })

  test('each card says its state in words and links its page and document', async () => {
    api({ 'GET /api/admin/users': page([owner.user, makeUser({ name: 'Ute Zwei' })]) })
    await renderApp('/welcome')
    expect(await screen.findByRole('heading', { level: 1, name: 'Erste Schritte' })).toBeVisible()
    await waitFor(() => expect(card('Personen einladen')).toHaveTextContent('Erledigt'))
    expect(within(card('Anmeldung über einen Anbieter')).getByText('Offen')).toBeVisible()
    const links = (name: string) =>
      within(card(name))
        .getAllByRole('link')
        .map((link) => link.getAttribute('href'))
    expect(links('Personen einladen')).toEqual([
      '/admin/users',
      expect.stringContaining('docs/de/ANMELDUNG.md#anmeldung-mit-passwort'),
    ])
    expect(links('Anmeldung über einen Anbieter')).toEqual([
      '/admin/sign-in',
      expect.stringContaining('docs/de/ANMELDUNG.md#selbstregistrierung-und-freigabe'),
    ])
    expect(links('Zweiter Faktor')[0]).toBe('/profile')
    expect(links('KI-Verbindung')[0]).toBe('/admin/ai')
    expect(links('Sicherung')[0]).toBe('/admin/backup')
    expect(links('Dokumente').every((href) => href?.startsWith('https://github.com/'))).toBe(true)
    expect(card('Anmeldung über einen Anbieter')).toHaveTextContent(/erst nach (deiner )?Freigabe/)
  })

  test('only the next open step stands out, the demo card too', async () => {
    const filled = () =>
      [...document.querySelectorAll('main article [data-slot="button"]')]
        .filter((button) => button.getAttribute('data-variant') === 'default')
        .map((button) => button.textContent)
    api({
      'GET /api/admin/users': page([owner.user, makeUser({ name: 'Ute Zwei' })]),
      'GET /api/admin/oidc-providers': page([{}]),
      'GET /api/auth/me/totp': {
        enabled_at: '2026-12-01T08:00:00Z',
        recovery_codes_left: 8,
        unavailable: null,
      },
      'GET /api/ai/connections': page([{}]),
      'GET /api/backups/archives': page([{}]),
    })
    await renderApp('/welcome')
    await screen.findByRole('heading', { level: 2, name: 'Demo-Daten' })
    await waitFor(() => expect(filled()).toEqual(['Demo-Daten laden …']))
  })

  test('the demo card opens the existing dialog', async () => {
    api()
    const { user } = await renderApp('/welcome')
    const demo = await screen.findByRole('heading', { level: 2, name: 'Demo-Daten' })
    await user.click(
      within(demo.closest('article')!).getByRole('button', { name: 'Demo-Daten laden …' }),
    )
    expect(await screen.findByRole('dialog', { name: 'Demo-Daten laden' })).toBeVisible()
  })

  test('a load is followed in place, and what it made shows once it is done', async () => {
    const load = (state: string) => ({
      ...freshDemo,
      fresh: false,
      load: {
        state,
        step: 'people',
        started_at: '2026-12-26T00:00:00Z',
        finished_at: null,
        error_code: null,
        archive: null,
        agents: null,
        requested_by: { id: owner.user.id, name: owner.user.name },
      },
    })
    let demo = load('running')
    const calls = api({ 'GET /api/admin/demo': () => demo })
    const { queryClient } = await renderApp('/welcome')
    expect(await screen.findByText(/Schritt: Personen/)).toBeVisible()
    const before = calls.find('GET', '/api/spaces').length
    demo = load('done')
    await act(() => queryClient.invalidateQueries({ queryKey: demoKey }))
    await waitFor(() => expect(card('Demo-Daten')).toHaveTextContent('Erledigt'))
    // The sidebar's spaces were read before the demo's space existed.
    await waitFor(() => expect(calls.find('GET', '/api/spaces').length).toBeGreaterThan(before))
  })

  test('the demo card is absent where the demo is switched off', async () => {
    api({ 'GET /api/admin/demo': apiError(404, 'backup.not_found') })
    await renderApp('/welcome')
    await screen.findByRole('heading', { level: 2, name: 'Sicherung' })
    await waitFor(() => expect(screen.queryByRole('heading', { name: 'Demo-Daten' })).toBeNull())
  })

  test('the page works in English', async () => {
    setLocale('en')
    // The interface speaks the person's stored language.
    api({ 'GET /api/auth/me': makeMe(OWNER, { locale: 'en' }) })
    await renderApp('/welcome')
    expect(await screen.findByRole('heading', { level: 1, name: 'First steps' })).toBeVisible()
    expect(screen.getByRole('heading', { level: 2, name: 'Invite people' })).toBeVisible()
  })

  test('the administration overview offers it to an owner alone', async () => {
    api()
    const { user, router } = await renderApp('/admin')
    await user.click(await screen.findByRole('link', { name: /Erste Schritte/ }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/welcome'))
  })
})

describe('the way to the first steps on the spaces page', () => {
  const general = makeSpace({ name: 'Allgemein', kind: 'open' })
  const start = () => screen.queryByRole('link', { name: /Erste Schritte/ })

  test('the owner of a fresh installation finds it', async () => {
    api({ 'GET /api/spaces': page([general]) })
    const { user, router } = await renderApp('/spaces')
    await user.click(await screen.findByRole('link', { name: /Erste Schritte/ }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/welcome'))
  })

  test('an installation in use shows it no more', async () => {
    const calls = api({
      'GET /api/spaces': page([general]),
      'GET /api/admin/demo': { ...freshDemo, fresh: false },
    })
    await renderApp('/spaces')
    await waitFor(() => expect(calls.find('GET', '/api/admin/demo')).toHaveLength(1))
    expect(start()).toBeNull()
  })

  const withoutDemo = {
    'GET /api/spaces': page([general]),
    'GET /api/admin/demo': apiError(404, 'backup.not_found'),
    'GET /api/tickets': page([]),
    'GET /api/spaces/:id/pages/tree': page([]),
  }

  test('with the demo switched off, an empty installation shows it all the same', async () => {
    api(withoutDemo)
    await renderApp('/spaces')
    expect(await screen.findByRole('link', { name: /Erste Schritte/ })).toBeVisible()
  })

  test.each([
    ['a second person', { 'GET /api/admin/users': page([owner.user, makeUser()]) }],
    ['a ticket', { 'GET /api/tickets': page([makeTicket()]) }],
    ['a page', { 'GET /api/spaces/:id/pages/tree': page([{ id: 'p-1' }]) }],
    ['a list that cannot be read', { 'GET /api/tickets': apiError(500, 'internal.error') }],
  ])('with the demo switched off, not with %s', async (_, found) => {
    const calls = api({ ...withoutDemo, ...found })
    await renderApp('/spaces')
    await waitFor(() => expect(calls.find('GET', '/api/tickets')).toHaveLength(1))
    await waitFor(() =>
      expect(calls.find('GET', `/api/spaces/${general.id}/pages/tree`)).toHaveLength(1),
    )
    await act(() => new Promise((done) => setTimeout(done, 50)))
    expect(start()).toBeNull()
  })

  test('nothing is asked before the spaces are known', async () => {
    let answer = () => {}
    const held = new Promise<void>((done) => (answer = done))
    const team = (name: string) => makeSpace({ name, kind: 'team' })
    const calls = api({
      'GET /api/spaces': () => held.then(() => page([team('Eins'), team('Zwei')])),
    })
    await renderApp('/spaces')
    answer()
    expect((await screen.findAllByText('Zwei')).length).toBeGreaterThan(0)
    expect(calls.find('GET', '/api/admin/demo')).toHaveLength(0)
  })

  test('nobody but the owner is asked or told', async () => {
    const calls = api({ 'GET /api/auth/me': makeMe(['user.manage']) })
    await renderApp('/spaces')
    await screen.findByText('Noch keine Bereiche.')
    expect(start()).toBeNull()
    expect(calls.find('GET', '/api/admin/demo')).toHaveLength(0)
  })
})
