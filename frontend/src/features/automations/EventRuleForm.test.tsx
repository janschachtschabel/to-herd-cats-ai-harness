import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import { apiError, makeEntry, makeMe, makeSpace, makeTag, mockApi, page } from '@/test/api'
import { HILDA_AGENT, makeAutomation } from '@/test/automations'
import { makeConversation, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

vi.mock('@/features/automations/zoned', async (original) => ({
  ...(await original<typeof import('./zoned')>()),
  viewerZone: () => 'Europe/Berlin',
}))

const me = makeMe(['directory.read', 'ai.use'])
const hilda = makeEntry({ type: 'agent', id: HILDA_AGENT.id, name: HILDA_AGENT.name })
const TERMS = [
  '2026-11-16T07:30:00Z',
  '2026-11-17T07:30:00Z',
  '2026-11-18T07:30:00Z',
  '2026-11-19T07:30:00Z',
  '2026-11-20T07:30:00Z',
]

function formApi(extra: Record<string, unknown> = {}) {
  const created = makeAutomation({ id: 'au-new' })
  return mockApi({
    ...shellRoutes(me),
    'GET /api/automations': page([]),
    'GET /api/directory': (call: { query: URLSearchParams }) =>
      page(call.query.get('type') === 'agent' ? [hilda] : []),
    'GET /api/agents/:id/watchable-spaces': page([{ id: 's-1', name: 'Support' }]),
    'POST /api/automations/preview': { terms: TERMS },
    'POST /api/automations': { status: 201, body: created },
    'GET /api/automations/au-new': created,
    'GET /api/automations/au-new/firings': page([]),
    ...(extra as Record<string, object>),
  })
}

async function openForm(path = '/automations') {
  const rendered = await renderApp(path)
  await rendered.user.click(
    await screen.findByRole('button', { name: 'Neue automatische Aufgabe' }),
  )
  const dialog = await screen.findByRole('dialog', { name: 'Neue automatische Aufgabe' })
  return { ...rendered, dialog }
}

async function pickHilda(user: Awaited<ReturnType<typeof renderApp>>['user'], dialog: HTMLElement) {
  await user.click(within(dialog).getByRole('combobox', { name: 'Agent' }))
  await user.click(await within(dialog).findByRole('option', { name: /Hilda/ }))
}

describe('making an event rule', () => {
  test('an event rule in a space I manage: hints, filters and quiet time', async () => {
    const space = makeSpace({ id: 's-1', name: 'Support', my_role: 'admin' })
    const channel = makeConversation({
      id: 'c-1',
      kind: 'channel',
      name: 'eingang',
      space_id: 's-1',
    })
    const bug = makeTag({ id: 't-bug', name: 'dringend', space_id: 's-1' })
    const api = formApi({
      'GET /api/spaces': page([space]),
      'GET /api/spaces/s-1': space,
      'GET /api/spaces/:id/pages/tree': page([]),
      'GET /api/spaces/s-1/automations': page([]),
      'GET /api/channels': page([channel]),
      'GET /api/tags': page([bug]),
    })
    const { user, dialog } = await openForm('/spaces/s-1/automations')
    await pickHilda(user, dialog)
    await user.type(within(dialog).getByRole('textbox', { name: 'Auftrag' }), 'Ordne ein.')
    await user.click(within(dialog).getByRole('radio', { name: /Bei Änderungen/ }))
    await user.selectOptions(
      within(dialog).getByRole('combobox', { name: 'Ereignis' }),
      'ticket.created',
    )
    expect(
      within(dialog).getByText(/handelt mit deinen Rechten am Ort der Regel/),
    ).toBeInTheDocument()
    expect(
      within(dialog).getByText(/nur, was ein Betrachter des Bereichs sieht/),
    ).toBeInTheDocument()
    await user.selectOptions(within(dialog).getByRole('combobox', { name: 'Kanal' }), 'c-1')
    await user.selectOptions(
      within(dialog).getByRole('combobox', { name: 'Nur Tickets mit Tag' }),
      't-bug',
    )
    await user.selectOptions(
      within(dialog).getByRole('combobox', { name: 'Nur Tickets der Art' }),
      'bug',
    )
    const quiet = within(dialog).getByRole('spinbutton', { name: 'Ruhezeit in Minuten' })
    await user.clear(quiet)
    await user.type(quiet, '10')
    await user.click(within(dialog).getByRole('button', { name: 'Anlegen' }))
    await waitFor(() => expect(api.find('POST', '/api/automations')).toHaveLength(1))
    expect(api.find('POST', '/api/automations')[0]?.body).toEqual({
      agent_id: HILDA_AGENT.id,
      place: { type: 'channel', conversation_id: 'c-1' },
      instruction: 'Ordne ein.',
      schedule: {
        kind: 'event',
        event_type: 'ticket.created',
        quiet_seconds: 600,
        filter_tag_id: 't-bug',
        filter_ticket_kind: 'bug',
      },
    })
  })

  test('outside a space a rule reports to me and names the space it listens to', async () => {
    const api = formApi({
      'GET /api/spaces': page([makeSpace({ id: 's-1', name: 'Support', my_role: 'viewer' })]),
    })
    const { user, dialog } = await openForm()
    await pickHilda(user, dialog)
    await user.type(within(dialog).getByRole('textbox', { name: 'Auftrag' }), 'Fasse zusammen.')
    await user.click(within(dialog).getByRole('radio', { name: /Bei Änderungen/ }))
    expect(within(dialog).queryByRole('radio', { name: /Kanal/ })).toBeNull()
    const quiet = within(dialog).getByRole('spinbutton', { name: 'Ruhezeit in Minuten' })
    expect(quiet).toHaveValue(30)
    await user.click(within(dialog).getByRole('button', { name: 'Anlegen' }))
    expect(within(dialog).getByText('Bitte einen Wissensbereich wählen.')).toBeInTheDocument()
    expect(api.find('POST', '/api/automations')).toHaveLength(0)
    await within(dialog).findByRole('option', { name: 'Support' })
    await user.selectOptions(
      within(dialog).getByRole('combobox', { name: /Wissensbereich, auf den/ }),
      's-1',
    )
    await user.selectOptions(
      within(dialog).getByRole('combobox', { name: 'Ereignis' }),
      'mail.received',
    )
    expect(quiet).toHaveValue(5)
    await user.click(within(dialog).getByRole('button', { name: 'Anlegen' }))
    await waitFor(() => expect(api.find('POST', '/api/automations')).toHaveLength(1))
    expect(api.find('POST', '/api/automations')[0]?.body).toMatchObject({
      place: { type: 'dm' },
      schedule: { kind: 'event', event_type: 'mail.received', watch_space_id: 's-1' },
    })
  })
})

describe('the space a rule watches', () => {
  const spaces = page([
    makeSpace({ id: 's-1', name: 'Support', my_role: 'viewer' }),
    makeSpace({ id: 's-2', name: 'Vertrieb', my_role: 'admin' }),
  ])
  const watch = (dialog: HTMLElement) =>
    within(dialog).getByRole('combobox', { name: /Wissensbereich, auf den/ })
  const names = (select: HTMLElement) =>
    within(select)
      .getAllByRole('option')
      .map((option) => option.textContent)

  test('only spaces the chosen agent reads too are offered, so nothing before one is', async () => {
    const api = formApi({ 'GET /api/spaces': spaces })
    const { user, dialog } = await openForm()
    await user.click(within(dialog).getByRole('radio', { name: /Bei Änderungen/ }))
    expect(watch(dialog)).toBeDisabled()
    expect(within(dialog).getByText(/Wähle zuerst einen Agenten/)).toBeInTheDocument()
    expect(names(watch(dialog))).toEqual(['Bereich wählen …'])
    await pickHilda(user, dialog)
    await waitFor(() => expect(names(watch(dialog))).toEqual(['Bereich wählen …', 'Support']))
    expect(api.find('GET', `/api/agents/${HILDA_AGENT.id}/watchable-spaces`)).toHaveLength(1)
  })

  test('my own space is called what it is called everywhere else', async () => {
    const own = makeSpace({
      id: 's-me',
      name: 'mia',
      kind: 'personal',
      owner_user_id: me.user.id,
      my_role: 'admin',
    })
    formApi({
      'GET /api/spaces': page([own]),
      'GET /api/agents/:id/watchable-spaces': page([{ id: 's-me', name: 'mia' }]),
    })
    const { user, dialog } = await openForm()
    await user.click(within(dialog).getByRole('radio', { name: /Bei Änderungen/ }))
    await pickHilda(user, dialog)
    await waitFor(() => expect(names(watch(dialog))).toEqual(['Bereich wählen …', 'Mein Bereich']))
  })

  test('the space one came from is named even when the agent does not read it', async () => {
    const vertrieb = makeSpace({ id: 's-2', name: 'Vertrieb', my_role: 'admin' })
    formApi({
      'GET /api/spaces': spaces,
      'GET /api/spaces/s-2': vertrieb,
      'GET /api/spaces/:id/pages/tree': page([]),
      'GET /api/spaces/s-2/automations': page([]),
      'GET /api/channels': page([]),
    })
    const { user, dialog } = await openForm('/spaces/s-2/automations')
    await pickHilda(user, dialog)
    await user.click(within(dialog).getByRole('radio', { name: /Bei Änderungen/ }))
    await user.click(within(dialog).getByRole('radio', { name: /Direktnachricht/ }))
    expect(
      await within(dialog).findByText(/Der Agent liest den Bereich „Vertrieb“ nicht/),
    ).toBeInTheDocument()
    expect(watch(dialog)).toHaveDisplayValue('Vertrieb')
  })

  test('a personal agent that is refused: its own advice, not that of adding it', async () => {
    formApi({
      'GET /api/spaces': spaces,
      'POST /api/automations': apiError(422, 'automation.personal_agent_not_member'),
    })
    const { user, dialog } = await openForm()
    await pickHilda(user, dialog)
    await user.type(within(dialog).getByRole('textbox', { name: 'Auftrag' }), 'Fasse zusammen.')
    await user.click(within(dialog).getByRole('radio', { name: /Bei Änderungen/ }))
    await within(dialog).findByRole('option', { name: 'Support' })
    await user.selectOptions(watch(dialog), 's-1')
    await user.click(within(dialog).getByRole('button', { name: 'Anlegen' }))
    expect(
      await within(dialog).findByText(/Dein persönlicher Agent arbeitet nur in deinem eigenen/),
    ).toBeInTheDocument()
  })
})

describe('changing an event rule', () => {
  test('a rule in my DM keeps the space it listens to and sends another one', async () => {
    const automation = makeAutomation({
      kind: 'event',
      cron: null,
      time_zone: null,
      next_due_at: null,
      upcoming: [],
      event_type: 'page.changed',
      quiet_seconds: 1800,
      watch_space: { id: 's-old', name: 'Handbuch' },
    })
    const api = mockApi({
      ...shellRoutes(me),
      'GET /api/spaces': page([makeSpace({ id: 's-1', name: 'Support', my_role: 'viewer' })]),
      'GET /api/agents/:id/watchable-spaces': page([{ id: 's-1', name: 'Support' }]),
      [`GET /api/automations/${automation.id}`]: automation,
      [`GET /api/automations/${automation.id}/firings`]: page([]),
      [`PATCH /api/automations/${automation.id}`]: automation,
    })
    const { user } = await renderApp(`/automations/${automation.id}`)
    expect(await screen.findByText(/Achtet auf Handbuch/)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Bearbeiten' }))
    const dialog = await screen.findByRole('dialog', { name: 'Aufgabe bearbeiten' })
    const watch = within(dialog).getByRole('combobox', { name: /Wissensbereich, auf den/ })
    expect(watch).toHaveDisplayValue('Handbuch')
    await within(dialog).findByRole('option', { name: 'Support' })
    await user.selectOptions(watch, 's-1')
    await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
    const path = `/api/automations/${automation.id}`
    await waitFor(() => expect(api.find('PATCH', path)).toHaveLength(1))
    expect(api.find('PATCH', path)[0]?.body).toMatchObject({
      schedule: { kind: 'event', event_type: 'page.changed', watch_space_id: 's-1' },
    })
  })
})
