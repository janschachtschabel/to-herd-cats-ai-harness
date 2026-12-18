import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { setLocale } from '@/lib/i18n'
import type { Permission, Schemas } from '@/lib/api'
import { apiError, makeMe, makeUser, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'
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

  test('the demo card opens the existing dialog', async () => {
    api()
    const { user } = await renderApp('/welcome')
    const demo = await screen.findByRole('heading', { level: 2, name: 'Demo-Daten' })
    await user.click(
      within(demo.closest('article')!).getByRole('button', { name: 'Demo-Daten laden …' }),
    )
    expect(await screen.findByRole('dialog', { name: 'Demo-Daten laden' })).toBeVisible()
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
