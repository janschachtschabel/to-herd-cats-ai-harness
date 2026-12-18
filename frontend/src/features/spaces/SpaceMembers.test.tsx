import { screen, waitFor, within } from '@testing-library/react'
import { beforeAll, describe, expect, test } from 'vitest'
import type { SpaceMember } from '@/lib/api'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'

/** Review rows R1–R3: roles explained, and asking before removing a member, giving
 *  „Verwalter“ or lowering one's own role. */
describe('space members', () => {
  beforeAll(async () => {
    await import('@/features/spaces/SpacePage')
  }, 60_000)

  function setUp() {
    const me = makeMe(['directory.read'])
    const space = makeSpace({ kind: 'team', name: 'Projekt Apfel', my_role: 'admin' })
    const members: SpaceMember[] = [
      { member_type: 'user', member_id: me.user.id, role: 'admin', name: 'Mia Muster' },
      { member_type: 'user', member_id: 'u-lea', role: 'viewer', name: 'Lea Löwe' },
    ]
    const api = mockApi({
      'GET /api/auth/me': me,
      'GET /api/spaces': page([space]),
      'GET /api/spaces/:id': space,
      'GET /api/spaces/:id/pages/tree': page([]),
      'GET /api/spaces/:id/members': () => page(members),
      'PUT /api/spaces/:id/members': (call) => ({ ...(call.body as object), name: 'x' }),
      'DELETE /api/spaces/:id/members/:type/:mid': { status: 204 },
      'GET /api/directory': page([]),
    })
    return { api, space }
  }

  test('the roles are explained next to every role select', async () => {
    setUp()
    await renderApp(`/spaces/${makeSpace().id}/settings`)
    const select = await screen.findByLabelText('Rolle von Lea Löwe')
    expect(select).toHaveAccessibleDescription(/Verwalter: dazu Mitglieder und Einstellungen/)
  })

  test('a plain role change goes at once; giving „Verwalter“ asks first', async () => {
    const { api, space } = setUp()
    const { user } = await renderApp(`/spaces/${space.id}/settings`)
    const select = await screen.findByLabelText('Rolle von Lea Löwe')
    await user.selectOptions(select, 'Autor')
    await waitFor(() => expect(api.find('PUT', `/api/spaces/${space.id}/members`)).toHaveLength(1))

    await user.selectOptions(select, 'Verwalter')
    const dialog = await screen.findByRole('dialog', { name: 'Lea Löwe zum Verwalter machen?' })
    expect(api.find('PUT', `/api/spaces/${space.id}/members`)).toHaveLength(1)
    await user.click(within(dialog).getByRole('button', { name: 'Verwalter machen' }))
    await waitFor(() =>
      expect(api.find('PUT', `/api/spaces/${space.id}/members`)[1]?.body).toEqual({
        member_type: 'user',
        member_id: 'u-lea',
        role: 'admin',
      }),
    )
  })

  test('lowering one\u2019s own role and removing a member ask; cancelling sends nothing', async () => {
    const { api, space } = setUp()
    const { user } = await renderApp(`/spaces/${space.id}/settings`)
    await user.selectOptions(await screen.findByLabelText('Rolle von Mia Muster'), 'Leser')
    let dialog = await screen.findByRole('dialog', {
      name: 'Deine eigene Rolle auf „Leser“ setzen?',
    })
    await user.click(within(dialog).getByRole('button', { name: 'Abbrechen' }))
    expect(api.find('PUT', `/api/spaces/${space.id}/members`)).toHaveLength(0)

    await user.click(screen.getByRole('button', { name: 'Lea Löwe entfernen' }))
    dialog = await screen.findByRole('dialog', { name: 'Lea Löwe aus dem Bereich entfernen?' })
    expect(dialog).toHaveTextContent('bleibt')
    await user.click(within(dialog).getByRole('button', { name: 'Entfernen' }))
    await waitFor(() =>
      expect(api.find('DELETE', `/api/spaces/${space.id}/members/user/u-lea`)).toHaveLength(1),
    )
  })
})

describe('the space rules line (R4)', () => {
  test('every member reads what holds for AI, agents and reviews', async () => {
    const space = makeSpace({
      kind: 'team',
      my_role: 'viewer',
      ai_policy: 'restricted',
      allowed_locations: ['eu', 'local'],
      agent_write_policy: 'propose',
      review_interval_days: 90,
    })
    mockApi({
      'GET /api/auth/me': makeMe([]),
      'GET /api/spaces': page([space]),
      'GET /api/spaces/:id': space,
      'GET /api/spaces/:id/pages/tree': page([]),
      'GET /api/spaces/:id/members': page([]),
    })
    await renderApp(`/spaces/${space.id}/settings`)
    expect(
      await screen.findByText('KI: nur EU, Lokal · Agenten: Vorschlagen · Prüffrist: 90 Tage'),
    ).toBeInTheDocument()
  })
})
