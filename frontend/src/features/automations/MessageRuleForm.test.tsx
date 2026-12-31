import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import { makeEntry, makeMe, makeSpace, mockApi, page } from '@/test/api'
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

const eingang = makeConversation({
  id: 'c-1',
  kind: 'channel',
  name: 'eingang',
  space_id: 's-1',
  can_post: true,
})
const manages = {
  'GET /api/spaces': page([makeSpace({ id: 's-1', name: 'Support', my_role: 'admin' })]),
  'GET /api/channels': page([eingang]),
}

describe('a rule about messages in channels', () => {
  test('from the template it listens in the channel it answers in', async () => {
    const api = formApi(manages)
    const { user, dialog } = await openForm()
    await pickHilda(user, dialog)
    await user.selectOptions(
      within(dialog).getByRole('combobox', { name: 'Mit einer Vorlage beginnen' }),
      'Fragen in einem Kanal beantworten',
    )
    expect(within(dialog).queryByRole('radio', { name: 'Ein Ticket' })).toBeNull()
    expect(within(dialog).getByText(/antwortet im Thread der Nachricht/)).toBeInTheDocument()
    await user.selectOptions(within(dialog).getByRole('combobox', { name: 'Kanal' }), 'c-1')
    await user.click(within(dialog).getByRole('button', { name: 'Anlegen' }))
    await waitFor(() => expect(api.find('POST', '/api/automations')).toHaveLength(1))
    expect(api.find('POST', '/api/automations')[0]?.body).toMatchObject({
      agent_id: HILDA_AGENT.id,
      place: { type: 'channel', conversation_id: 'c-1' },
      instruction: expect.stringContaining('Lies die neuen Nachrichten.'),
      schedule: { kind: 'event', event_type: 'message.posted', quiet_seconds: 60 },
    })
  })

  test('reporting to me it listens to one channel of the space, or to all', async () => {
    const api = formApi(manages)
    const { user, dialog } = await openForm()
    await pickHilda(user, dialog)
    await user.type(within(dialog).getByRole('textbox', { name: 'Auftrag' }), 'Sag Bescheid.')
    await user.click(within(dialog).getByRole('radio', { name: /Bei Änderungen/ }))
    await user.selectOptions(
      within(dialog).getByRole('combobox', { name: 'Ereignis' }),
      'message.posted',
    )
    await within(dialog).findByRole('option', { name: 'Support' })
    await user.selectOptions(
      within(dialog).getByRole('combobox', { name: /Wissensbereich, auf den/ }),
      's-1',
    )
    const channel = within(dialog).getByRole('combobox', {
      name: 'Kanal, auf den der Agent achtet',
    })
    expect(channel).toHaveDisplayValue('Alle Kanäle des Bereichs')
    await user.selectOptions(channel, 'c-1')
    await user.click(within(dialog).getByRole('button', { name: 'Anlegen' }))
    await waitFor(() => expect(api.find('POST', '/api/automations')).toHaveLength(1))
    expect(api.find('POST', '/api/automations')[0]?.body).toMatchObject({
      place: { type: 'dm' },
      schedule: {
        kind: 'event',
        event_type: 'message.posted',
        watch_space_id: 's-1',
        channel_id: 'c-1',
      },
    })
  })

  test('who manages no space is offered no channel to answer in', async () => {
    formApi({
      ...manages,
      'GET /api/spaces': page([makeSpace({ id: 's-1', name: 'Support', my_role: 'editor' })]),
    })
    const { user, dialog } = await openForm()
    await user.selectOptions(
      within(dialog).getByRole('combobox', { name: 'Mit einer Vorlage beginnen' }),
      'Neue Tickets einordnen',
    )
    expect(within(dialog).queryByRole('radio', { name: 'Ein Kanal' })).toBeNull()
    expect(
      within(dialog).getByRole('combobox', { name: /Wissensbereich, auf den/ }),
    ).toBeInTheDocument()
  })
})

describe('starting from a template', () => {
  test('an instruction typed oneself is kept; one of a template is replaced', async () => {
    formApi()
    const { user, dialog } = await openForm()
    const template = within(dialog).getByRole('combobox', { name: 'Mit einer Vorlage beginnen' })
    await user.selectOptions(template, 'Wochenbericht schreiben')
    const task = () =>
      within(dialog).getByRole<HTMLTextAreaElement>('textbox', { name: /Auftrag|Checkliste/ })
    expect(task().value).toContain('Bericht über die letzten sieben Tage')
    await user.selectOptions(template, 'Eigenes Postfach durchsehen')
    expect(task().value).toContain('E-Mails in meinem Postfach')
    expect(within(dialog).getByText(/Öffne dein Postfach vorher/)).toBeInTheDocument()
    await user.type(task(), ' Danke.')
    await user.selectOptions(template, 'Wiki pflegen')
    expect(task().value).toContain('Danke.')
  })

  test('a channel chosen before that no longer fits is not sent (F-I1)', async () => {
    const foreign = makeConversation({
      id: 'c-2',
      kind: 'channel',
      name: 'plausch',
      space_id: 's-2',
      can_post: true,
    })
    const api = formApi({
      'GET /api/spaces': page([
        makeSpace({ id: 's-1', name: 'Support', my_role: 'admin' }),
        makeSpace({ id: 's-2', name: 'Fremd', my_role: 'editor' }),
      ]),
      'GET /api/channels': page([eingang, foreign]),
    })
    const { user, dialog } = await openForm()
    await pickHilda(user, dialog)
    await user.click(within(dialog).getByRole('radio', { name: 'Ein Kanal' }))
    await within(dialog).findByRole('option', { name: /plausch/ })
    const channel = () => within(dialog).getByRole('combobox', { name: 'Kanal' })
    await user.selectOptions(channel(), 'c-2')
    await user.selectOptions(
      within(dialog).getByRole('combobox', { name: 'Mit einer Vorlage beginnen' }),
      'Fragen in einem Kanal beantworten',
    )
    expect(channel()).toHaveValue('')
    await user.click(within(dialog).getByRole('button', { name: 'Anlegen' }))
    await waitFor(() => expect(channel()).toBeInvalid())
    expect(api.find('POST', '/api/automations')).toHaveLength(0)
  })

  test('who manages no space is not offered to answer in a channel (F-I6)', async () => {
    formApi({
      'GET /api/spaces': page([makeSpace({ id: 's-1', name: 'Support', my_role: 'editor' })]),
      'GET /api/channels': page([eingang]),
    })
    const { dialog } = await openForm()
    await within(dialog).findByRole('option', { name: 'Neue Tickets einordnen' })
    expect(
      within(dialog).queryByRole('option', { name: 'Fragen in einem Kanal beantworten' }),
    ).toBeNull()
  })
})
