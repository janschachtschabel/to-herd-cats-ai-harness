import { screen, waitFor, within } from '@testing-library/react'
import { beforeAll, describe, expect, test } from 'vitest'
import type { Permission } from '@/lib/api'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'

const ADMIN: Permission[] = ['group.manage', 'directory.read', 'space.create']
const ID = '0197a000-0000-7000-8000-000000000017'
const IT = { id: ID, name: 'IT', description: null, is_team: true, version: 1 }
const EDITORS = { id: 'red', name: 'Redaktion', description: null, is_team: false, version: 1 }

const teamApi = (more: Parameters<typeof mockApi>[0] = {}, permissions = ADMIN) =>
  mockApi({
    'GET /api/auth/me': makeMe(permissions, { id: 'mia' }),
    'GET /api/spaces': page([]),
    'GET /api/teams': page([{ id: ID, name: 'IT' }]),
    'GET /api/admin/groups': page([IT, EDITORS]),
    [`GET /api/admin/groups/${ID}`]: IT,
    [`GET /api/admin/groups/${ID}/members`]: page([]),
    'GET /api/admin/users': page([]),
    'GET /api/directory': page([
      { type: 'user', id: 'ben', name: 'Ben Wolf' },
      { type: 'user', id: 'eva', name: 'Eva Kern' },
    ]),
    ...more,
  })

describe('teams', () => {
  beforeAll(async () => {
    await Promise.all([
      import('@/features/admin/groups/GroupsPage'),
      import('@/features/admin/groups/GroupPage'),
      import('@/features/spaces/SpacesPage'),
      import('@/features/people/TeamPage'),
    ])
  }, 60_000)

  test('the administration marks teams among the groups', async () => {
    teamApi()
    await renderApp('/admin/groups')
    const team = (await screen.findByRole('link', { name: 'IT' })).closest('tr')!
    expect(within(team).getByText('Team')).toBeInTheDocument()
    const group = screen.getByRole('link', { name: 'Redaktion' }).closest('tr')!
    expect(within(group).queryByText('Team')).toBeNull()
  })

  test('a team is made with its people and a new space, then opens', async () => {
    const api = teamApi({ 'POST /api/teams': { team: IT, space: makeSpace() } })
    const { user, router } = await renderApp('/admin/groups')
    await user.click(await screen.findByRole('button', { name: 'Team anlegen' }))
    const dialog = await screen.findByRole('dialog')
    await user.click(within(dialog).getByRole('button', { name: 'Team anlegen' }))
    expect(await within(dialog).findByText('Das Team braucht einen Namen.')).toBeInTheDocument()
    expect(api.find('POST', '/api/teams')).toHaveLength(0)

    await user.type(within(dialog).getByLabelText('Name'), ' IT ')
    expect(within(dialog).getByLabelText(/^Neuen Bereich „IT“ anlegen/)).toBeChecked()
    for (const name of ['Ben Wolf', 'Eva Kern']) {
      await user.click(within(dialog).getByRole('combobox', { name: 'Personen' }))
      await user.click(await within(dialog).findByRole('option', { name: new RegExp(name) }))
    }
    await user.click(within(dialog).getByRole('button', { name: 'Eva Kern entfernen' }))
    await user.click(within(dialog).getByRole('button', { name: 'Team anlegen' }))
    await waitFor(() => expect(router.state.location.pathname).toBe(`/admin/groups/${ID}`))
    expect(api.find('POST', '/api/teams')[0]?.body).toEqual({
      name: 'IT',
      description: null,
      member_ids: ['ben'],
      role: 'editor',
      create_space: true,
    })
  })

  test('a team takes a space there is: managed, shared and free ones only', async () => {
    let taken = false
    const api = teamApi({
      'GET /api/spaces': () =>
        page([
          makeSpace({ id: 'free', name: 'Technik', team: taken ? { id: 'x', name: 'V' } : null }),
          makeSpace({ name: 'Vergeben', team: { id: 'x', name: 'Vertrieb' } }),
          makeSpace({ name: 'Nur Autor', my_role: 'editor' }),
          makeSpace({ name: 'Privat', kind: 'personal', owner_user_id: 'mia' }),
        ]),
      'POST /api/teams': () => {
        taken = true
        return apiError(409, 'spaces.team_taken')
      },
    })
    const { user } = await renderApp('/admin/groups')
    await user.click(await screen.findByRole('button', { name: 'Team anlegen' }))
    const dialog = await screen.findByRole('dialog')
    await user.type(within(dialog).getByLabelText('Name'), 'IT')
    await user.click(within(dialog).getByLabelText(/^Vorhandenen Bereich nehmen/))
    const which = await within(dialog).findByLabelText('Welcher Bereich?')
    expect(
      within(which)
        .getAllByRole('option')
        .map((o) => o.textContent),
    ).toEqual(['Bitte wählen …', 'Technik'])
    await user.click(within(dialog).getByRole('button', { name: 'Team anlegen' }))
    expect(await within(dialog).findByText('Bitte einen Bereich auswählen.')).toBeInTheDocument()
    await user.selectOptions(which, 'Technik')
    const role = within(dialog).getByLabelText('Was das Team dort darf')
    await user.selectOptions(role, 'viewer')
    // A short name in the list, what it allows below it.
    expect(role).toHaveDisplayValue('Leser')
    expect(role).toHaveAccessibleDescription(/^Darf alles lesen/)
    // One role is explained at a time, so none may lean on the one before it.
    for (const name of ['Autor', 'Moderator', 'Verwalter']) {
      await user.selectOptions(role, name)
      expect(role).toHaveAccessibleDescription(/^Darf lesen/)
    }
    await user.selectOptions(role, 'viewer')
    await user.click(within(dialog).getByRole('button', { name: 'Team anlegen' }))
    expect(
      await within(dialog).findByText(/gehört inzwischen zu einem anderen Team/),
    ).toBeInTheDocument()
    expect(api.find('POST', '/api/teams')[0]?.body).toMatchObject({
      space_id: 'free',
      role: 'viewer',
    })
    // It is no longer on offer, and pressing again asks for another one.
    await waitFor(() => expect(within(which).queryByRole('option', { name: 'Technik' })).toBeNull())
    await user.click(within(dialog).getByRole('button', { name: 'Team anlegen' }))
    expect(await within(dialog).findByText('Bitte einen Bereich auswählen.')).toBeInTheDocument()
    expect(api.find('POST', '/api/teams')).toHaveLength(1)
  })

  test('a deleted team is not asked for again', async () => {
    const api = teamApi({ [`DELETE /api/admin/groups/${ID}`]: { status: 204 } })
    const { user, router } = await renderApp(`/admin/groups/${ID}`)
    await user.click(await screen.findByRole('button', { name: 'Löschen' }))
    await user.click(
      within(await screen.findByRole('alertdialog')).getByRole('button', { name: 'Löschen' }),
    )
    await waitFor(() => expect(router.state.location.pathname).toBe('/admin/groups'))
    expect(api.find('GET', `/api/admin/groups/${ID}`)).toHaveLength(1)
    expect(api.find('GET', `/api/admin/groups/${ID}/members`)).toHaveLength(1)
  })

  test("a team's page names its spaces and says what deleting it means", async () => {
    const api = teamApi({
      'GET /api/spaces': (call) =>
        page(call.query.get('team_id') === ID ? [makeSpace({ name: 'Betrieb' })] : []),
    })
    const { user } = await renderApp(`/admin/groups/${ID}`)
    const spaces = await screen.findByRole('region', { name: 'Bereiche des Teams' })
    expect(await within(spaces).findByRole('link', { name: 'Betrieb' })).toBeInTheDocument()
    // It speaks of the team, and people are searched for as in the dialog.
    expect(screen.getByRole('heading', { name: 'Personen' })).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: 'Person hinzufügen' })).toHaveAccessibleDescription(
      /Wer im Team ist/,
    )
    expect(screen.getByRole('main')).not.toHaveTextContent(/Gruppe(?!n)/)
    await user.click(screen.getByRole('button', { name: 'Löschen' }))
    expect(await screen.findByText(/Die Bereiche mit ihrem Inhalt bleiben/)).toBeInTheDocument()
    expect(api.find('GET', '/api/spaces').some((c) => c.query.get('team_id') === ID)).toBe(true)
  })

  test('a further space of the team starts with the team chosen', async () => {
    const api = teamApi({ 'POST /api/spaces': apiError(404, 'teams.not_found') })
    const { user } = await renderApp(`/admin/groups/${ID}`)
    await user.click(await screen.findByRole('button', { name: 'Bereich anlegen' }))
    const dialog = await screen.findByRole('dialog')
    expect(within(dialog).getByRole('combobox', { name: 'Gehört zum Team' })).toHaveValue(ID)
    await user.type(within(dialog).getByLabelText('Name'), 'Netz')
    await user.click(within(dialog).getByRole('button', { name: 'Anlegen' }))
    expect(await within(dialog).findByText('Dieses Team gibt es nicht mehr.')).toBeInTheDocument()
    expect(api.find('POST', '/api/spaces')[0]?.body).toMatchObject({ name: 'Netz', team_id: ID })
  })

  test('the spaces stand under their teams, an open one marked, personal ones last', async () => {
    teamApi({
      'GET /api/spaces': page([
        makeSpace({ name: 'Allgemein', kind: 'open' }),
        makeSpace({ name: 'Betrieb', kind: 'open', team: { id: ID, name: 'IT' } }),
        makeSpace({ name: 'Kampagnen', team: { id: 'ma', name: 'Marketing' } }),
        makeSpace({ name: 'Mia', kind: 'personal', owner_user_id: 'mia' }),
      ]),
    })
    await renderApp('/spaces')
    const main = screen.getByRole('main')
    await within(main).findByRole('link', { name: /Betrieb.*Offen/ })
    expect(
      within(main)
        .getAllByRole('heading', { level: 2 })
        .map((h) => h.textContent),
    ).toEqual(['IT', 'Marketing', 'Ohne Team', 'Persönliche Bereiche'])
  })

  test('the team page shows only the people of the team chosen', async () => {
    const person = { position: '', photo_tag: null }
    const api = teamApi({
      'GET /api/people': page([
        { ...person, id: 'ben', name: 'Ben Wolf', teams: [{ id: ID, name: 'IT' }] },
        { ...person, id: 'eva', name: 'Eva Kern', teams: [] },
      ]),
    })
    const { user } = await renderApp('/team')
    expect(await screen.findByRole('link', { name: /Ben Wolf/ })).toHaveTextContent('Teams: IT')
    await user.selectOptions(await screen.findByLabelText('Nach Team filtern'), 'IT')
    await waitFor(() =>
      expect(api.find('GET', '/api/people').at(-1)?.query.get('team_id')).toBe(ID),
    )
  })

  test('teams that cannot be read are said beside the filter, asked for once', async () => {
    const api = teamApi({
      'GET /api/teams': apiError(500, 'internal.error'),
      'GET /api/people': page([]),
    })
    await renderApp('/team')
    expect(await screen.findByLabelText('Nach Team filtern')).toBeInTheDocument()
    expect(await screen.findByRole('alert')).toBeInTheDocument()
    const asked = api.find('GET', '/api/teams').length
    await new Promise((resolve) => setTimeout(resolve, 100))
    expect(api.find('GET', '/api/teams')).toHaveLength(asked)
  })

  test('a team deleted while it filters the people says so and can be left', async () => {
    let teams = [{ id: ID, name: 'IT' }]
    const api = teamApi({ 'GET /api/teams': () => page(teams), 'GET /api/people': page([]) })
    const { user, queryClient } = await renderApp('/team')
    const filter = await screen.findByLabelText('Nach Team filtern')
    await user.selectOptions(filter, 'IT')
    teams = []
    await queryClient.invalidateQueries({ queryKey: ['teams'] })
    expect(await screen.findByRole('option', { name: 'Team gibt es nicht mehr' })).toBeVisible()
    await user.selectOptions(filter, 'Alle Teams')
    await waitFor(() =>
      expect(api.find('GET', '/api/people').at(-1)?.query.get('team_id')).toBeNull(),
    )
  })
})
