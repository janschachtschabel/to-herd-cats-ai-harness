import { act, screen, waitFor, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import type { Schemas } from '@/lib/api'
import { apiError, makeMe, mockApi, page, type Call } from '@/test/api'
import { renderApp } from '@/test/render'

// Audit 9, AU9-1. The group list is saved as a whole at one version, which stands for
// what the person read. On a second visit the page mounts with the cached list, the
// version behind it is refreshed, the list on the screen is not: saving it silently
// throws away what a colleague added in between (the pattern of AU5-4 and AU5-6).

const target = { connection_id: 'c-1', connection_name: 'Stub', model: 'm-1' }
const group = (id: string, name: string): Schemas['GroupAssignmentOut'] =>
  ({ group_id: id, group_name: name, target }) as Schemas['GroupAssignmentOut']

const connection = {
  id: 'c-1',
  name: 'Stub',
  models: ['m-1', 'm-2'],
  enabled: true,
  purpose: 'chat',
} as Schemas['ConnectionOut']

function installation() {
  const now = {
    version: 7,
    groups: [group('g-1', 'Büro')],
    default: target as typeof target | null,
  }
  const api = mockApi({
    'GET /api/auth/me': makeMe(['ai.manage', 'directory.read']),
    'GET /api/spaces': page([]),
    'GET /api/ai/connections': page([connection]),
    'GET /api/ai/assignments': () => ({
      default: now.default,
      personal_agents: true,
      version: now.version,
    }),
    'GET /api/ai/assignments/groups': () => page(now.groups),
    'GET /api/ai/assignments/users': page([]),
    'GET /api/ai/budgets': page([]),
    'PUT /api/ai/assignments/groups': { default: target, personal_agents: true, version: 9 },
    'PUT /api/ai/assignments/default': { default: target, personal_agents: true, version: 9 },
  })
  return { now, api }
}

/** Open the page, leave it, a colleague changes the assignments, come back. */
async function revisit(change: (now: ReturnType<typeof installation>['now']) => void) {
  const { now, api } = installation()
  const app = await renderApp('/admin/ai/assignments')
  await screen.findByText('1. Büro')
  await act(() => app.router.navigate({ to: '/admin/ai/budgets' }))
  await waitFor(() => expect(screen.queryByText('1. Büro')).toBeNull())
  change(now)
  now.version = 8
  const asked = api.find('GET', '/api/ai/assignments').length
  await act(() => app.router.navigate({ to: '/admin/ai/assignments' }))
  await waitFor(() => expect(api.find('GET', '/api/ai/assignments').length).toBeGreaterThan(asked))
  await waitFor(() => expect(app.queryClient.isFetching()).toBe(0))
  return { ...app, api }
}

test('a group a colleague assigned meanwhile is not dropped by saving the list', async () => {
  const { user, api } = await revisit((now) => now.groups.push(group('g-2', 'Lager')))
  const section = await screen.findByRole('region', { name: /Gruppen/ })
  await user.click(within(section).getByRole('button', { name: /speichern/i }))
  await waitFor(() => expect(api.find('PUT', '/api/ai/assignments/groups')).toHaveLength(1))
  const body = api.find('PUT', '/api/ai/assignments/groups')[0]!.body as {
    items: { group_id: string }[]
    version: number
  }
  // Either the list as it is now goes at its version, or the old one at the old (409).
  const sent = { groups: body.items.map((item) => item.group_id), version: body.version }
  expect([
    { groups: ['g-1', 'g-2'], version: 8 },
    { groups: ['g-1'], version: 7 },
  ]).toContainEqual(sent)
})

test('the standard shown on a second visit is the stored one', async () => {
  await revisit((now) => {
    now.default = null // a colleague took AI away from everyone without an assignment
  })
  const section = await screen.findByRole('region', { name: 'Standard der Organisation' })
  expect(within(section).getByLabelText('Verbindung')).toHaveValue('')
})

test('what is being typed stays when the assignments cannot be read again', async () => {
  let failing = false
  mockApi({
    'GET /api/auth/me': makeMe(['ai.manage', 'directory.read']),
    'GET /api/spaces': page([]),
    'GET /api/ai/connections': page([connection]),
    'GET /api/ai/assignments': () =>
      failing ? apiError(500, 'internal') : { default: target, personal_agents: true, version: 7 },
    'GET /api/ai/assignments/groups': page([group('g-1', 'Büro')]),
    'GET /api/ai/assignments/users': page([]),
  })
  const { user, queryClient } = await renderApp('/admin/ai/assignments')
  const section = await screen.findByRole('region', { name: 'Standard der Organisation' })
  await user.selectOptions(within(section).getByLabelText('Modell'), 'm-2')
  failing = true
  await act(() => queryClient.refetchQueries({ queryKey: ['ai', 'assignments'] }))
  expect(await screen.findByRole('alert')).toBeInTheDocument()
  expect(within(section).getByLabelText('Modell')).toHaveValue('m-2')
  expect(section).toBeInTheDocument()
})

test('every page of the group list is read before it can be saved as a whole', async () => {
  const api = mockApi({
    'GET /api/auth/me': makeMe(['ai.manage', 'directory.read']),
    'GET /api/spaces': page([]),
    'GET /api/ai/connections': page([connection]),
    'GET /api/ai/assignments': { default: target, personal_agents: true, version: 7 },
    'GET /api/ai/assignments/groups': (call: Call) =>
      call.query.get('cursor')
        ? page([group('g-2', 'Lager')])
        : page([group('g-1', 'Büro')], 'c-2'),
    'GET /api/ai/assignments/users': page([]),
    'PUT /api/ai/assignments/groups': { default: target, personal_agents: true, version: 8 },
  })
  const { user } = await renderApp('/admin/ai/assignments')
  const section = await screen.findByRole('region', { name: /Gruppen/ })
  await user.click(within(section).getByRole('button', { name: /speichern/i }))
  await waitFor(() => expect(api.find('PUT', '/api/ai/assignments/groups')).toHaveLength(1))
  expect(api.find('PUT', '/api/ai/assignments/groups')[0]!.body).toMatchObject({
    items: [{ group_id: 'g-1' }, { group_id: 'g-2' }],
    version: 7,
  })
})
