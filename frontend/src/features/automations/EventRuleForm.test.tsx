import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import { makeEntry, makeMe, makeSpace, makeTag, mockApi, page } from '@/test/api'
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
    await user.selectOptions(watch, 's-1')
    await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
    const path = `/api/automations/${automation.id}`
    await waitFor(() => expect(api.find('PATCH', path)).toHaveLength(1))
    expect(api.find('PATCH', path)[0]?.body).toMatchObject({
      schedule: { kind: 'event', event_type: 'page.changed', watch_space_id: 's-1' },
    })
  })
})
