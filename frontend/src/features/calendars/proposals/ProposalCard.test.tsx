import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar, makeEvent, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import type { EventProposal } from './queries'

const me = makeMe([], { id: 'user-me', time_zone: 'Europe/Berlin' })
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })

function makeProposal(overrides: Partial<EventProposal> = {}): EventProposal {
  return {
    id: 'prop-1',
    run_id: 'run-1',
    agent_id: 'agent-1',
    calendar_id: 'cal-team',
    title: 'Planung',
    description: '',
    location: 'Raum 2',
    all_day: false,
    starts_at: '2026-11-19T13:00:00Z',
    ends_at: '2026-11-19T14:00:00Z',
    first_day: null,
    last_day: null,
    time_zone: 'Europe/Berlin',
    rrule: null,
    visibility: 'default',
    busy: true,
    attendees: [],
    state: 'open',
    event_id: null,
    created_at: '2026-11-18T09:30:00Z',
    expires_at: '2026-12-03T13:00:00Z',
    version: 3,
    ...overrides,
  }
}

beforeEach(() => localStorage.clear())

function proposalApi(extra: Record<string, unknown> = {}) {
  let open = [makeProposal()]
  const api = mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([apfel]),
    'GET /api/calendar/events': page([makeOccurrence({ calendar_id: 'cal-team' })]),
    'GET /api/calendar/overlays': page([]),
    'GET /api/calendar/proposals': () => page(open),
    'POST /api/calendar/proposals/prop-1/accept': () => {
      open = []
      return makeEvent({ id: 'ev-new', calendar_id: 'cal-team', title: 'Planung' })
    },
    'POST /api/calendar/proposals/prop-1/reject': () => {
      open = []
      return makeProposal({ state: 'rejected', version: 4 })
    },
    ...extra,
  })
  return api
}

async function findCard() {
  const view = await renderApp('/calendar?view=day&date=2026-11-19')
  const card = await screen.findByRole('article', { name: 'Vorschlag: Planung' })
  return { ...view, card }
}

describe('an agent’s proposal in the calendar', () => {
  test('shows what, when (in her zone) and where, asked for the view’s range', async () => {
    const api = proposalApi()
    const { card } = await findCard()
    expect(within(card).getByText('Planung')).toBeInTheDocument()
    expect(within(card).getByText(/14:00/)).toBeInTheDocument()
    expect(within(card).getByText(/Apfel · Raum 2/)).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Ein Vorschlag eines Agenten' })).toBeVisible()
    const [asked] = api.find('GET', '/api/calendar/proposals')
    expect(asked!.query.get('from')).toBe('2026-11-18T23:00:00.000Z')
    expect(asked!.query.get('to')).toBe('2026-11-19T23:00:00.000Z')
  })

  test('accepting sends the version read and the card goes; the window is asked again', async () => {
    const api = proposalApi()
    const { user, card } = await findCard()
    const windows = api.find('GET', '/api/calendar/events').length
    await user.click(within(card).getByRole('button', { name: 'Annehmen' }))
    await waitFor(() =>
      expect(screen.queryByRole('article', { name: 'Vorschlag: Planung' })).toBeNull(),
    )
    expect(api.find('POST', '/api/calendar/proposals/prop-1/accept')[0]!.body).toEqual({
      version: 3,
    })
    await waitFor(() =>
      expect(api.find('GET', '/api/calendar/events').length).toBeGreaterThan(windows),
    )
  })

  test('rejecting sends the version read and the card goes', async () => {
    const api = proposalApi()
    const { user, card } = await findCard()
    await user.click(within(card).getByRole('button', { name: 'Ablehnen' }))
    await waitFor(() =>
      expect(screen.queryByRole('article', { name: 'Vorschlag: Planung' })).toBeNull(),
    )
    expect(api.find('POST', '/api/calendar/proposals/prop-1/reject')[0]!.body).toEqual({
      version: 3,
    })
  })

  test('a refusal is said in words and the proposals are read again', async () => {
    const api = proposalApi({
      'POST /api/calendar/proposals/prop-1/accept': apiError(409, 'event_proposal.expired'),
    })
    const { user, card } = await findCard()
    const asked = api.find('GET', '/api/calendar/proposals').length
    await user.click(within(card).getByRole('button', { name: 'Annehmen' }))
    expect(await within(card).findByRole('alert')).toHaveTextContent(
      'Der Vorschlag ist abgelaufen (nach 14 Tagen).',
    )
    await waitFor(() =>
      expect(api.find('GET', '/api/calendar/proposals').length).toBeGreaterThan(asked),
    )
  })

  test('the private mark, when it was proposed, and the invitees by name on demand', async () => {
    const long = `${'Bitte vorher lesen. '.repeat(10)}Ende.`
    const shown = makeProposal({
      visibility: 'private',
      description: long,
      attendees: [
        { type: 'user', id: 'user-bob', name: 'Bob' },
        { type: 'agent', id: 'agent-2', name: 'Ava' },
        { type: 'user', id: 'user-gone', name: null },
      ],
    })
    proposalApi({ 'GET /api/calendar/proposals': page([shown]) })
    const { user, card } = await findCard()
    expect(within(card).getByText(/^Privat:/)).toBeInTheDocument()
    expect(within(card).getByText(/vorgeschlagen .*10:30/)).toBeInTheDocument()
    const more = within(card).getByRole('button', { name: 'Mehr anzeigen' })
    expect(more).toHaveAttribute('aria-expanded', 'false')
    await user.click(more)
    expect(within(card).getByRole('button', { name: 'Weniger anzeigen' })).toBeInTheDocument()
    const invited = within(card).getByRole('button', { name: '3 Eingeladene' })
    expect(within(card).queryByRole('list')).toBeNull()
    await user.click(invited)
    const names = within(within(card).getByRole('list')).getAllByRole('listitem')
    expect(names.map((n) => n.textContent)).toEqual([
      'Bob',
      'Ava',
      'Nicht mehr in der Organisation',
    ])
  })

  test('with none open nothing is shown', async () => {
    proposalApi({ 'GET /api/calendar/proposals': page([]) })
    await renderApp('/calendar?view=day&date=2026-11-19')
    await screen.findByRole('button', { name: /Teamrunde/ })
    expect(screen.queryByRole('heading', { name: /Vorschl/ })).toBeNull()
  })
})

describe('the AI mark on an event a run made', () => {
  test('the event view says an agent made it', async () => {
    const made = makeEvent({ id: 'ev', calendar_id: 'cal-team', by_agent: true })
    mockApi({
      ...shellRoutes(me, [team]),
      'GET /api/calendars': page([apfel]),
      'GET /api/calendar/events': page([
        makeOccurrence({ event_id: 'ev', calendar_id: 'cal-team' }),
      ]),
      'GET /api/calendar/overlays': page([]),
      'GET /api/calendar/proposals': page([]),
      'GET /api/events/ev': made,
      'GET /api/events/ev/attendees': page([]),
      'GET /api/events/ev/reminders': { minutes: [] },
    })
    const { user } = await renderApp('/calendar?date=2026-11-19')
    await user.click(await screen.findByRole('button', { name: /Teamrunde/ }))
    const dialog = await screen.findByRole('dialog', { name: 'Teamrunde' })
    expect(await within(dialog).findByText('Von einem Agenten angelegt')).toBeInTheDocument()
  })
})
