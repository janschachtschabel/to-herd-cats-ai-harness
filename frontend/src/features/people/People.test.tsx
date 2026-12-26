import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { Permission } from '@/lib/api'
import { apiError, type Call, makeMe, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'

const BEN = { id: 'ben', name: 'Ben Wolf', position: 'Vertrieb', photo_tag: 'abc', teams: [] }
const PROFILE = { ...BEN, introduction: 'Ich betreue den Norden.\nFrag mich nach Angeboten.' }

const teamApi = (
  permissions: Permission[] = ['directory.read'],
  more: Parameters<typeof mockApi>[0] = {},
) =>
  mockApi({
    'GET /api/auth/me': makeMe(permissions, { id: 'mia' }),
    'GET /api/spaces': page([]),
    'GET /api/teams': page([]),
    'GET /api/people': page([
      BEN,
      { id: 'mia', name: 'Mia Muster', position: '', photo_tag: null, teams: [] },
    ]),
    'GET /api/people/ben': { ...PROFILE, is_active: true },
    ...more,
  })

describe('the team', () => {
  test('the sidebar leads to everybody, with positions; a person to their profile', async () => {
    teamApi()
    const { user, router } = await renderApp('/spaces')
    await user.click(await screen.findByRole('link', { name: 'Personen' }))
    const ben = await screen.findByRole('link', { name: /Ben Wolf/ })
    expect(ben).toHaveTextContent('Vertrieb')
    expect(screen.getByRole('link', { name: 'Mia Muster (du)' })).toBeInTheDocument()
    await user.click(ben)
    expect(await screen.findByRole('heading', { name: 'Ben Wolf', level: 1 })).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/team/ben')
    expect(screen.getByText(/Ich betreue den Norden/)).toHaveClass('whitespace-pre-line')
  })

  test('a search asks the server by name or position', async () => {
    const api = teamApi()
    const { user } = await renderApp('/team')
    await user.type(await screen.findByLabelText('Nach Name oder Position suchen'), 'Vert')
    await waitFor(() => expect(api.find('GET', '/api/people').at(-1)?.query.get('q')).toBe('Vert'))
  })

  test('a guest is offered no team', async () => {
    teamApi([])
    await renderApp('/spaces')
    await screen.findByRole('heading', { name: 'Bereiche', level: 1 })
    expect(screen.queryByRole('link', { name: 'Personen' })).toBeNull()
  })

  test('a message starts from the profile', async () => {
    const api = teamApi(['directory.read'], {
      'POST /api/dms': { id: 'dm-1' },
    })
    const { user, router } = await renderApp('/team/ben')
    await user.click(await screen.findByRole('button', { name: 'Nachricht schreiben' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/c/dm-1'))
    expect(api.calls.filter((call: Call) => call.method === 'POST')).toHaveLength(1)
  })

  test("one's own leads to editing, not to a message", async () => {
    teamApi(['directory.read'], {
      'GET /api/people/mia': {
        id: 'mia',
        name: 'Mia Muster',
        position: '',
        introduction: '',
        photo_tag: null,
        teams: [],
        is_active: true,
      },
    })
    await renderApp('/team/mia')
    const main = within(screen.getByRole('main'))
    expect(await main.findByRole('link', { name: 'Profil bearbeiten' })).toHaveAttribute(
      'href',
      '/profile',
    )
    expect(main.getByText('Du hast dich noch nicht vorgestellt.')).toBeInTheDocument()
    expect(main.queryByRole('button', { name: 'Nachricht schreiben' })).toBeNull()
  })

  test('a deactivated person is named and not written to', async () => {
    teamApi(['directory.read'], {
      'GET /api/people/ben': {
        ...PROFILE,
        position: '',
        introduction: '',
        photo_tag: null,
        teams: [],
        is_active: false,
      },
    })
    await renderApp('/team/ben')
    expect(await screen.findByText('Dieses Konto ist deaktiviert.')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Nachricht schreiben' })).toBeNull()
  })

  test('an unknown person is said in words', async () => {
    teamApi(['directory.read'], {
      'GET /api/people/ben': apiError(404, 'people.not_found'),
    })
    await renderApp('/team/ben')
    expect(await screen.findByText('Diese Person gibt es nicht.')).toBeInTheDocument()
  })
})
