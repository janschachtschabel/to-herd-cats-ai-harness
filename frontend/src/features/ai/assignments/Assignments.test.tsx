import { act, screen, waitFor, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import type { Schemas } from '@/lib/api'
import { apiError, makeMe, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'

// Who uses which model: saved at the version the parts share.

const connection = {
  id: 'c-1',
  name: 'Stub',
  models: ['gpt-6-luna', 'gpt-6-luna-mini'],
  enabled: true,
  purpose: 'chat',
} as Schemas['ConnectionOut']

test('the standard assignment is saved with the shared version', async () => {
  const api = mockApi({
    'GET /api/auth/me': makeMe(['ai.manage', 'directory.read']),
    'GET /api/spaces': page([]),
    'GET /api/ai/connections': page([connection]),
    'GET /api/ai/assignments': { default: null, personal_agents: true, version: 7 },
    'GET /api/ai/assignments/groups': page([]),
    'GET /api/ai/assignments/users': page([]),
    'PUT /api/ai/assignments/default': (call) => ({
      default: { ...(call.body as { target: object }).target, connection_name: 'Stub' },
      version: 8,
    }),
  })
  const { user } = await renderApp('/admin/ai/assignments')
  const section = await screen.findByRole('region', { name: 'Standard der Organisation' })
  await user.selectOptions(within(section).getByLabelText('Verbindung'), 'Stub')
  await user.selectOptions(within(section).getByLabelText('Modell'), 'gpt-6-luna-mini')
  await user.click(within(section).getByRole('button', { name: 'Speichern' }))
  expect(await within(section).findByText('Gespeichert.')).toBeInTheDocument()
  expect(api.find('PUT', '/api/ai/assignments/default')[0]?.body).toEqual({
    target: { connection_id: connection.id, model: 'gpt-6-luna-mini' },
    version: 7,
  })
})

test('an assignment changed elsewhere is not written over; one of her own saves is no conflict', async () => {
  let version = 7
  const api = mockApi({
    'GET /api/auth/me': makeMe(['ai.manage', 'directory.read']),
    'GET /api/spaces': page([]),
    'GET /api/ai/connections': page([connection]),
    'GET /api/ai/assignments': () => ({ default: null, personal_agents: true, version }),
    'GET /api/ai/assignments/groups': page([]),
    'GET /api/ai/assignments/users': page([]),
    'PUT /api/ai/assignments/default': (call) => {
      const body = call.body as { target: object; version: number }
      if (body.version !== version) return apiError(409, 'ai.assignment_version_conflict')
      version += 1
      return { default: { ...body.target, connection_name: 'Stub' }, version }
    },
  })
  const { user, queryClient } = await renderApp('/admin/ai/assignments')
  const section = await screen.findByRole('region', { name: 'Standard der Organisation' })
  const save = () => user.click(within(section).getByRole('button', { name: 'Speichern' }))
  const sent = () =>
    api
      .find('PUT', '/api/ai/assignments/default')
      .map((call) => (call.body as { version: number }).version)
  await user.selectOptions(within(section).getByLabelText('Verbindung'), 'Stub')
  await save()
  await within(section).findByText('Gespeichert.')
  await user.selectOptions(within(section).getByLabelText('Modell'), 'gpt-6-luna-mini')
  await save()
  await waitFor(() => expect(sent()).toEqual([7, 8]))
  await within(section).findByText('Gespeichert.')

  version = 20 // somebody else saved; a refetch in the background brings it
  await user.selectOptions(within(section).getByLabelText('Modell'), 'gpt-6-luna')
  await act(() => queryClient.refetchQueries())
  await save()
  expect(await within(section).findByText(/inzwischen geändert/)).toBeInTheDocument()
  expect(sent()).toEqual([7, 8, 9])
})
