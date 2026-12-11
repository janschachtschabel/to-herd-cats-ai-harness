// Review of M10 task 17 (R17-1, R17-5, R17-6): proofs, expected to fail until fixed.
import { screen, waitFor, within } from '@testing-library/react'
import i18next from 'i18next'
import { describe, expect, test } from 'vitest'
import { makeMe, mockApi, page } from '@/test/api'
import { makeConflict } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { keptView } from './kept'

const me = makeMe(['calendar.sync'], { id: 'user-me', time_zone: 'Europe/Berlin' })

/** A weekly series as `canonical.kept` writes it, one occurrence changed here. */
const series = {
  uid: 'uid-1',
  event: {
    start: '2026-11-24T09:00:00',
    seconds: 5400,
    zone: 'Europe/Berlin',
    all_day: false,
    rule: 'FREQ=WEEKLY',
    rdates: [],
    exdates: ['2026-12-08T09:00:00'],
    status: 'confirmed',
    busy: true,
    title: 'Teamrunde',
    location: 'Raum 4',
    description: 'Wie immer',
    visibility: 'default',
    addresses: [],
  },
  overrides: {
    '2026-12-01T09:00:00': {
      at: '2026-12-01T13:00:00+00:00',
      seconds: 3600,
      status: 'confirmed',
      busy: true,
      title: 'Teamrunde mit Vorstand',
      location: 'Großer Saal',
      description: 'Bitte Zahlen mitbringen',
      visibility: 'default',
      addresses: ['gast@example.com'],
    },
  },
}

describe('review 17: the kept version', () => {
  test('R17-1 a changed occurrence shows what it held (title, place, text, guests)', async () => {
    mockApi({
      ...shellRoutes(me),
      'GET /api/calendar/conflicts': page([makeConflict({ id: 'c-1', kept: series })]),
    })
    await renderApp('/calendar/conflicts')
    const kept = await screen.findByRole('article', { name: 'Teamrunde' })
    expect(within(kept).getByText(/Teamrunde mit Vorstand/)).toBeInTheDocument()
    expect(within(kept).getByText(/Großer Saal/)).toBeInTheDocument()
    expect(within(kept).getByText(/Bitte Zahlen mitbringen/)).toBeInTheDocument()
    expect(within(kept).getByText(/gast@example\.com/)).toBeInTheDocument()
  })

  test('R17-1 a series says how long it lasts and which occurrences were left out', () => {
    const view = keptView(series, 'de', 'Europe/Berlin', i18next.t)
    const text = JSON.stringify(view)
    expect(text).toMatch(/10:30|1,5|90/) // 09:00 + 5400 s
    expect(text).toMatch(/08\.12\.2026|8\.12\.2026/) // the EXDATE
  })

  test('R17-5 an all-day series names a changed occurrence by its day, not by 00:00', () => {
    const view = keptView(
      {
        uid: 'u',
        event: {
          start: '2026-11-24T00:00:00',
          seconds: 86400,
          zone: null,
          all_day: true,
          rule: 'FREQ=WEEKLY',
          rdates: [],
          exdates: [],
          status: 'confirmed',
          busy: false,
          title: 'Messe',
        },
        overrides: {
          '2026-12-01T00:00:00': { day: '2026-12-02', days: 1, status: 'confirmed', busy: false },
        },
      },
      'de',
      'Europe/Berlin',
      i18next.t,
    )
    expect(view.overrides[0]?.label).not.toMatch(/00:00/)
  })

  test('R17-6 after „Erledigt“ the focus is not lost to the document', async () => {
    let gone = false
    const api = mockApi({
      ...shellRoutes(me),
      'GET /api/calendar/conflicts': () =>
        page(
          gone
            ? [makeConflict({ id: 'c-2' })]
            : [makeConflict({ id: 'c-1' }), makeConflict({ id: 'c-2' })],
        ),
      'DELETE /api/calendar/conflicts/:id': () => {
        gone = true
        return { status: 204 }
      },
    })
    const { user } = await renderApp('/calendar/conflicts')
    const cards = await screen.findAllByRole('article', { name: 'Budgetrunde' })
    await user.click(within(cards[0]!).getByRole('button', { name: 'Erledigt' }))
    await waitFor(() => expect(api.find('DELETE', '/api/calendar/conflicts/c-1')).toHaveLength(1))
    await waitFor(() => expect(screen.getAllByRole('article')).toHaveLength(1))
    expect(document.activeElement).not.toBe(document.body)
  })
})
