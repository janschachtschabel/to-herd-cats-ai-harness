import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, mockApi, page } from '@/test/api'
import { makeConflict } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const me = makeMe(['calendar.sync'], { id: 'user-me', time_zone: 'Europe/Berlin' })

function conflictsApi(extra: Record<string, unknown> = {}) {
  return mockApi({ ...shellRoutes(me), 'GET /api/calendar/conflicts': page([]), ...extra })
}

describe('the conflict list', () => {
  test('shows the kept version read-only, with no way to restore it', async () => {
    conflictsApi({
      'GET /api/calendar/conflicts': page([makeConflict({ id: 'c-1', event_id: 'event-1' })]),
    })
    await renderApp('/calendar/conflicts')
    const kept = await screen.findByRole('article', { name: 'Budgetrunde' })
    expect(within(kept).getByText('Raum 4')).toBeInTheDocument()
    expect(within(kept).getByText('Zahlen mitbringen')).toBeInTheDocument()
    expect(within(kept).getByText('gast@example.com')).toBeInTheDocument()
    expect(within(kept).getByText(/24\.11\.2026.*10:00/)).toBeInTheDocument()
    expect(within(kept).queryByRole('textbox')).toBeNull()
    expect(
      within(kept)
        .getAllByRole('button')
        .map((b) => b.textContent),
    ).toEqual(['Erledigt'])
    expect(within(kept).getByRole('link', { name: 'Termin öffnen' })).toHaveAttribute(
      'href',
      '/calendar?event=event-1',
    )
  })

  test('done dismisses the kept version', async () => {
    let gone = false
    const api = conflictsApi({
      'GET /api/calendar/conflicts': () => page(gone ? [] : [makeConflict({ id: 'c-1' })]),
      'DELETE /api/calendar/conflicts/:id': () => {
        gone = true
        return { status: 204 }
      },
    })
    const { user } = await renderApp('/calendar/conflicts')
    const kept = await screen.findByRole('article', { name: 'Budgetrunde' })
    await user.click(within(kept).getByRole('button', { name: 'Erledigt' }))
    await waitFor(() => expect(api.find('DELETE', '/api/calendar/conflicts/c-1')).toHaveLength(1))
    expect(await screen.findByText('Keine Konflikte.')).toBeInTheDocument()
  })

  test('a version whose event went at the provider says so, with nothing to open', async () => {
    conflictsApi({
      'GET /api/calendar/conflicts': page([
        makeConflict({ id: 'c-2', event_id: null, remote_deleted: true }),
      ]),
    })
    await renderApp('/calendar/conflicts')
    const kept = await screen.findByRole('article', { name: 'Budgetrunde' })
    expect(within(kept).getByText(/beim Kalenderdienst gelöscht/)).toBeInTheDocument()
    expect(within(kept).queryByRole('link')).toBeNull()
  })

  test('a series names its rule and its changed occurrences', async () => {
    conflictsApi({
      'GET /api/calendar/conflicts': page([
        makeConflict({
          id: 'c-3',
          kept: {
            uid: 'u',
            event: {
              start: '2026-11-23T09:00:00',
              seconds: 1800,
              zone: 'Europe/Berlin',
              all_day: false,
              rule: 'FREQ=WEEKLY;BYDAY=MO',
              rdates: [],
              exdates: [],
              status: 'confirmed',
              busy: true,
              title: 'Wochenstart',
              location: null,
              description: null,
              visibility: 'private',
              addresses: [],
            },
            overrides: {
              '2026-11-30T09:00:00': {
                at: '2026-11-30T10:00:00+00:00',
                seconds: 1800,
                status: 'cancelled',
                busy: true,
                title: 'Wochenstart',
                location: null,
                description: null,
                visibility: 'private',
                addresses: [],
              },
            },
          },
        }),
      ]),
    })
    await renderApp('/calendar/conflicts')
    const kept = await screen.findByRole('article', { name: 'Wochenstart' })
    expect(within(kept).getByText('Wöchentlich am Montag')).toBeInTheDocument()
    expect(within(kept).getByText('privat')).toBeInTheDocument()
    expect(within(kept).getByText(/Geänderte Vorkommen/)).toBeInTheDocument()
    expect(within(kept).getByText(/abgesagt/)).toBeInTheDocument()
  })

  test('none is said', async () => {
    conflictsApi()
    await renderApp('/calendar/conflicts')
    expect(await screen.findByText('Keine Konflikte.')).toBeInTheDocument()
  })
})
