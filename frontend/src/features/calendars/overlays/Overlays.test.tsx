import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import type { Schemas } from '@/lib/api'
import { makeMe, makeSpace, mockApi, page, type Call } from '@/test/api'
import { makeCalendar, makeOccurrence } from '@/test/calendars'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { firstDayOnly, overlaysByDay } from './place'

type Overlay = Schemas['OverlayOut']

const ZONE = 'Europe/Berlin'
const team = makeSpace({ id: 'space-team', name: 'Projekt Apfel', my_role: 'editor' })
const apfel = makeCalendar({ id: 'cal-team', space_id: 'space-team', name: 'Apfel' })

const ticket: Overlay = {
  kind: 'tickets',
  id: 'ticket-1',
  space_id: 'space-team',
  starts_on: '2026-11-19',
  ends_on: '2026-11-19',
  ref: 'HC-12',
  title: 'Angebot prüfen',
  at: null,
}
const sprint: Overlay = {
  kind: 'sprints',
  id: 'sprint-1',
  space_id: 'space-team',
  starts_on: '2026-11-16',
  ends_on: '2026-11-27',
  ref: 'sprint-1',
  title: 'Sprint 7',
  at: null,
}
const automation: Overlay = {
  kind: 'automations',
  id: 'auto-1',
  space_id: null,
  starts_on: '2026-11-19',
  ends_on: '2026-11-19',
  ref: 'auto-1',
  title: 'Berichtsagent',
  at: '2026-11-19T07:30:00Z',
}

beforeEach(() => localStorage.clear())

function overlayApi(permissions: Parameters<typeof makeMe>[0] = ['ai.use']) {
  const me = makeMe(permissions, { id: 'user-me', time_zone: ZONE })
  return mockApi({
    ...shellRoutes(me, [team]),
    'GET /api/calendars': page([apfel]),
    'GET /api/calendar/events': page([]),
    'GET /api/calendar/overlays': (call: Call) => {
      const kinds = (call.query.get('kinds') ?? '').split(',')
      return page([sprint, ticket, automation].filter((o) => kinds.includes(o.kind)))
    },
  })
}

describe('overlays in the calendar', () => {
  test('the view’s days are asked in the person’s zone and each overlay links to its thing', async () => {
    const api = overlayApi()
    const { user, router } = await renderApp('/calendar?date=2026-11-19&view=week')
    const due = await screen.findByRole('link', { name: /^HC-12 Angebot prüfen/ })
    expect(due).toHaveAttribute('href', '/tickets/12')
    expect(screen.getAllByRole('link', { name: /^Sprint 7/ })[0]).toHaveAttribute(
      'href',
      '/spaces/space-team/sprints',
    )
    expect(screen.getByRole('link', { name: /^08:30 Berichtsagent/ })).toHaveAttribute(
      'href',
      '/automations/auto-1',
    )
    const asked = api.find('GET', '/api/calendar/overlays')[0]!
    expect(asked.query.get('from')).toBe('2026-11-16')
    expect(asked.query.get('to')).toBe('2026-11-23')
    expect(asked.query.get('time_zone')).toBe(ZONE)
    expect(asked.query.get('kinds')).toBe('tickets,sprints,automations')
    await user.click(due)
    await waitFor(() => expect(router.state.location.pathname).toBe('/tickets/12'))
  })

  test('a kind switched off is neither asked nor shown, and stays off in this browser', async () => {
    const api = overlayApi()
    const { user } = await renderApp('/calendar?date=2026-11-19&view=week')
    await screen.findAllByRole('link', { name: /^Sprint 7/ })
    const switches = screen.getByRole('group', { name: 'Im Kalender einblenden' })
    await user.click(within(switches).getByRole('checkbox', { name: 'Sprints' }))
    await waitFor(() => expect(screen.queryByRole('link', { name: /^Sprint 7/ })).toBeNull())
    expect(api.find('GET', '/api/calendar/overlays').at(-1)!.query.get('kinds')).toBe(
      'tickets,automations',
    )
    expect(JSON.parse(localStorage.getItem('herd.calendar.overlays')!)).toEqual(['sprints'])
    await user.click(within(switches).getByRole('checkbox', { name: 'Ticket-Fälligkeiten' }))
    await waitFor(() => expect(screen.queryByRole('link', { name: /HC-12/ })).toBeNull())
    await waitFor(() =>
      expect(api.find('GET', '/api/calendar/overlays').at(-1)!.query.get('kinds')).toBe(
        'automations',
      ),
    )
    // Every kind off: nothing more is asked, and nothing shows.
    const before = api.find('GET', '/api/calendar/overlays').length
    await user.click(within(switches).getByRole('checkbox', { name: 'Automatische Aufgaben' }))
    await waitFor(() => expect(screen.queryByRole('link', { name: /Berichtsagent/ })).toBeNull())
    expect(api.find('GET', '/api/calendar/overlays')).toHaveLength(before)
  })

  test('without AI there is no switch for automations and none are asked', async () => {
    const api = overlayApi([])
    await renderApp('/calendar?date=2026-11-19&view=week')
    await screen.findByRole('link', { name: /^HC-12/ })
    const switches = screen.getByRole('group', { name: 'Im Kalender einblenden' })
    expect(within(switches).queryByRole('checkbox', { name: 'Automatische Aufgaben' })).toBeNull()
    expect(api.find('GET', '/api/calendar/overlays')[0]!.query.get('kinds')).toBe('tickets,sprints')
  })

  test('the month shows one line of them and counts the rest toward „+N weitere“', async () => {
    overlayApi()
    await renderApp('/calendar?date=2026-11-19')
    const day = await screen.findByRole('gridcell', { name: /19\. November 2026/ })
    // Ticket and automation lie on the 19th: one line, one more counted. The sprint
    // running through it stands on its first day and at the start of each week.
    const shown = await within(day).findAllByRole('link')
    expect(shown).toHaveLength(1)
    expect(shown[0]).toHaveAttribute('tabindex', '-1')
    expect(within(day).getByRole('button', { name: /^\+1 weitere/ })).toBeInTheDocument()
    const on = (day: RegExp) =>
      within(screen.getByRole('gridcell', { name: day })).queryByRole('link', { name: /^Sprint 7/ })
    expect(on(/16\. November 2026/)).toBeInTheDocument()
    expect(on(/17\. November 2026/)).toBeNull()
    expect(on(/23\. November 2026/)).toBeInTheDocument()
  })

  test('the agenda lists a day that holds only overlays', async () => {
    overlayApi()
    await renderApp('/calendar?date=2026-11-19&view=agenda')
    expect(
      await screen.findByRole('heading', { name: 'Donnerstag, 19. November 2026' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /^HC-12 Angebot prüfen/ })).toBeInTheDocument()
  })
})

describe('overlays beside a search and a paged agenda', () => {
  test('a title search shows no overlays', async () => {
    overlayApi()
    const { user } = await renderApp('/calendar?date=2026-11-19&view=week')
    await screen.findByRole('link', { name: /^HC-12/ })
    await user.type(screen.getByRole('searchbox', { name: 'Termine suchen' }), 'Budget')
    await waitFor(() => expect(screen.queryByRole('link', { name: /^HC-12/ })).toBeNull())
  })

  test('while the agenda has more to load, overlays stop at the last day loaded', async () => {
    const me = makeMe([], { id: 'user-me', time_zone: ZONE })
    mockApi({
      ...shellRoutes(me, [team]),
      'GET /api/calendars': page([apfel]),
      'GET /api/calendar/events': page(
        [
          makeOccurrence({
            title: 'Frühtermin',
            calendar_id: 'cal-team',
            start: '2026-11-17T09:00:00Z',
            end: '2026-11-17T10:00:00Z',
          }),
        ],
        'more',
      ),
      'GET /api/calendar/overlays': page([ticket]),
    })
    await renderApp('/calendar?date=2026-11-16&view=agenda')
    await screen.findByRole('button', { name: /Frühtermin/ })
    expect(screen.getByRole('button', { name: 'Weitere Termine laden' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: /^HC-12/ })).toBeNull()
  })
})

describe('placing overlays on days', () => {
  test('a sprint stands where it begins in the range and a week on, not on every day', () => {
    const days = overlaysByDay([automation, ticket, sprint], {
      first: '2026-11-18',
      last: '2026-11-20',
    })
    expect([...days.keys()]).toEqual(['2026-11-18', '2026-11-19'])
    expect(days.get('2026-11-18')!.map((o) => o.id)).toEqual(['sprint-1'])
    expect(days.get('2026-11-19')!.map((o) => o.id)).toEqual(['ticket-1', 'auto-1'])
    const month = overlaysByDay([sprint], { first: '2026-11-09', last: '2026-12-06' })
    expect([...month.keys()]).toEqual(['2026-11-16', '2026-11-23'])
  })
})

describe('the agenda names a sprint once', () => {
  test('a sprint stays on the first day it lies on', () => {
    const days = firstDayOnly(
      overlaysByDay([automation, ticket, sprint], { first: '2026-11-18', last: '2026-11-20' }),
    )
    expect([...days.keys()]).toEqual(['2026-11-18', '2026-11-19'])
    expect(days.get('2026-11-18')!.map((o) => o.id)).toEqual(['sprint-1'])
    expect(days.get('2026-11-19')!.map((o) => o.id)).toEqual(['ticket-1', 'auto-1'])
  })

  test('the agenda shows the sprint once, with its days', async () => {
    overlayApi()
    await renderApp('/calendar?date=2026-11-16&view=agenda')
    const sprints = await screen.findAllByRole('link', { name: /^Sprint 7/ })
    expect(sprints).toHaveLength(1)
    expect(sprints[0]).toHaveTextContent(/16\.[\s\S]*27\. Nov/)
    // The 17th held nothing but the sprint.
    expect(screen.queryByRole('heading', { name: 'Dienstag, 17. November 2026' })).toBeNull()
  })
})
