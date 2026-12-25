import { QueryClientProvider } from '@tanstack/react-query'
import { renderHook, screen, waitFor, within } from '@testing-library/react'
import type { ReactNode } from 'react'
import { expect, test } from 'vitest'
import { createQueryClient } from '@/app/queryClient'
import { agentToolsQuery, useSetAgentLevel } from '@/features/agents/adminQueries'
import { AgentDialog } from '@/features/agents/AgentDialog'
import { ExternalAgentDialog } from '@/features/agents/external/ExternalAgentDialog'
import { agentQuery, type Agent } from '@/features/agents/queries'
import type { Connection } from '@/features/ai/display'
import type { Schemas } from '@/lib/api'
import { apiError, makeMe, makeSpace, makeUser, mockApi, page } from '@/test/api'
import { makeCalendar } from '@/test/calendars'
import { arrives, Live, noop } from '@/test/liveRow'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { renderWithRouter } from '@/test/withRouter'

// Audit 9, the unproved notes about dialogs.

test('a new agent gets the first model, also when the connections are read late', async () => {
  const me = makeMe(['agent.manage', 'ai.manage'])
  const api = mockApi({
    'GET /api/auth/me': me,
    'POST /api/agents': apiError(403, 'permission.denied'),
  })
  const stub = {
    id: 'c-1',
    name: 'Stub',
    models: ['m-1', 'm-2'],
    enabled: true,
    purpose: 'chat',
  } as Connection
  const { user } = await renderWithRouter(
    <Live
      first={[] as Connection[]}
      form={(connections) => <AgentDialog open connections={connections} onOpenChange={noop} />}
    />,
  )
  await user.type(await screen.findByLabelText('Name'), 'Hilda')
  expect(screen.getByRole('button', { name: 'Anlegen' })).toBeDisabled() // no model yet
  arrives([stub])
  expect(await screen.findByText(/m-1/)).toBeInTheDocument()
  expect(screen.getByLabelText('Name')).toHaveValue('Hilda')
  await user.click(screen.getByRole('button', { name: 'Anlegen' }))
  await waitFor(() =>
    expect(api.find('POST', '/api/agents')[0]?.body).toMatchObject({
      name: 'Hilda',
      connection_id: 'c-1',
      model: 'm-1',
    }),
  )
})

test('a calendar that cannot be loaded again keeps the conflict and can be saved', async () => {
  const me = makeMe([], { id: 'user-me', time_zone: 'Europe/Berlin' })
  const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'moderator' })
  let failing = false
  mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': () =>
      failing
        ? apiError(403, 'calendar.not_allowed')
        : page([makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })]),
    'GET /api/calendar/events': page([]),
    'GET /api/calendar/overlays': page([]),
    'PATCH /api/calendars/cal-team': apiError(409, 'calendar.version_conflict'),
  })
  const { user } = await renderApp('/calendar?date=2026-11-19')
  await user.click(await screen.findByRole('button', { name: 'Aktionen für Apfel' }))
  await user.click(await screen.findByRole('menuitem', { name: 'Bearbeiten …' }))
  const dialog = await screen.findByRole('dialog')
  await user.type(within(dialog).getByRole('textbox', { name: 'Name' }), ' neu')
  await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
  failing = true
  await user.click(await within(dialog).findByRole('button', { name: 'Aktuelle Fassung laden' }))
  await waitFor(() =>
    expect(within(dialog).getByRole('button', { name: 'Speichern' })).toBeEnabled(),
  )
  expect(within(dialog).getByRole('button', { name: 'Aktuelle Fassung laden' })).toBeEnabled()
  expect(within(dialog).getByRole('textbox', { name: 'Name' })).toHaveValue('Apfel neu')
})

test('a new person starts with the language of whoever adds them', async () => {
  const api = mockApi({
    'GET /api/auth/me': makeMe(['user.manage'], { locale: 'en' }),
    'GET /api/spaces': page([]),
    'GET /api/admin/users': page([]),
    'POST /api/admin/users': { status: 201, body: makeUser() },
  })
  const { user } = await renderApp('/admin/users')
  await user.click(await screen.findByRole('button', { name: 'Add person' }))
  const dialog = await screen.findByRole('dialog')
  await user.type(within(dialog).getByLabelText('Name'), 'Ann')
  await user.type(within(dialog).getByLabelText('Email address'), 'ann@example.com')
  await user.click(within(dialog).getByRole('button', { name: 'Add' }))
  await waitFor(() => expect(api.find('POST', '/api/admin/users')).toHaveLength(1))
  expect(api.find('POST', '/api/admin/users')[0]!.body).toMatchObject({ locale: 'en' })
})

test('a saved level is the one shown, without waiting for the next read', async () => {
  const saved = { id: 'ag-1', name: 'Hilda', level: 3, version: 5 } as Agent
  mockApi({
    'PATCH /api/agents/ag-1': saved,
    'GET /api/agents': page([]),
  })
  const client = createQueryClient()
  const tools = { agent_id: 'ag-1', level: 1, max_level: 4, version: 4, tools: [] }
  client.setQueryData(agentToolsQuery('ag-1').queryKey, tools as Schemas['AgentToolsOut'])
  client.setQueryData(agentQuery('ag-1').queryKey, { ...saved, level: 1, version: 4 })
  const { result } = renderHook(() => useSetAgentLevel('ag-1'), {
    wrapper: ({ children }: { children: ReactNode }) => (
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    ),
  })
  await result.current.mutateAsync({ level: 3, version: 4 })
  expect(client.getQueryData(agentToolsQuery('ag-1').queryKey)).toMatchObject({
    level: 3,
    max_level: 4,
    version: 5,
  })
  expect(client.getQueryData(agentQuery('ag-1').queryKey)).toMatchObject({ level: 3, version: 5 })
})

test('what an external agent is stands in its dialog once', async () => {
  mockApi({ 'GET /api/auth/me': makeMe(['agent.manage']) })
  await renderWithRouter(<ExternalAgentDialog open onOpenChange={noop} />)
  const dialog = await screen.findByRole('dialog')
  const words = dialog.getAttribute('aria-describedby')
  const explained = document.getElementById(words!)!.textContent
  expect(explained).toBeTruthy()
  expect(within(dialog).getAllByText(explained)).toHaveLength(1)
})
