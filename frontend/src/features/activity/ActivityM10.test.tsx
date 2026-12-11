import { screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, test, vi } from 'vitest'
import { makeMe, mockApi, page } from '@/test/api'
import { makeEvent } from '@/test/calendars'
import { makeActivity, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import type { ActivityCalendarEvent } from '@/lib/api'

function calendarEntry(
  reason: 'invitation' | 'invite_reply' | 'event_reminder',
  event: Partial<ActivityCalendarEvent> = {},
) {
  return makeActivity({
    reason,
    conversation: null,
    message_id: null,
    author: null,
    snippet: '',
    calendar_event: {
      id: `ev-${reason}-${event.title ?? 'Planung'}`,
      title: 'Planung',
      starts_at: '2026-11-23T09:00:00Z',
      ends_at: '2026-11-23T10:00:00Z',
      all_day: false,
      cancelled: false,
      response: 'needs_action',
      occurs_at: null,
      redacted: false,
      ...event,
    },
  })
}

describe('activity entries of M10 (invitations)', () => {
  test('an invitation names the event, its start and one’s own answer, and no author', async () => {
    mockApi({
      ...shellRoutes(makeMe([])),
      'GET /api/activity': page([
        calendarEntry('invitation'),
        calendarEntry('invitation', { title: 'Sommerfest', cancelled: true }),
        calendarEntry('invitation', {
          title: 'Klausur',
          all_day: true,
          starts_at: '2026-11-25T00:00:00Z',
          response: 'tentative',
        }),
        calendarEntry('invite_reply', { title: 'Retro', response: null }),
      ]),
    })
    await renderApp('/activity')
    const invited = (await screen.findByText('Du bist zu „Planung“ eingeladen.')).closest('li')!
    expect(invited).toHaveTextContent('Deine Antwort: noch offen')
    expect(invited).not.toHaveTextContent('Unbekannt')
    expect(within(invited).getByRole('button', { name: 'Öffnen' })).toBeInTheDocument()
    const cancelled = screen.getByText('„Sommerfest“ wurde abgesagt.').closest('li')!
    expect(cancelled).not.toHaveTextContent('Deine Antwort')
    const allDay = screen.getByText('Du bist zu „Klausur“ eingeladen.').closest('li')!
    expect(allDay).toHaveTextContent('25.11.2026')
    expect(allDay).toHaveTextContent('Deine Antwort: vielleicht')
    const replied = screen
      .getByText('Für „Retro“ hat jemand abgesagt oder „vielleicht“ geantwortet.')
      .closest('li')!
    expect(replied).not.toHaveTextContent('Deine Antwort')
  })

  test('an invitation offers answers: the event is read for its version, then answered', async () => {
    const entry = calendarEntry('invitation', { id: 'ev-1' })
    const api = mockApi({
      ...shellRoutes(makeMe([])),
      'GET /api/activity': page([
        entry,
        calendarEntry('invitation', { title: 'Sommerfest', cancelled: true }),
        calendarEntry('invite_reply', { title: 'Retro', response: null }),
      ]),
      'GET /api/events/ev-1': makeEvent({
        id: 'ev-1',
        starts_at: '2026-11-23T09:00:00Z',
        ends_at: '2026-11-23T10:00:00Z',
        version: 7,
      }),
      'POST /api/events/ev-1/response': { status: 200, body: {} },
    })
    const { user } = await renderApp('/activity')
    const invited = (await screen.findByText('Du bist zu „Planung“ eingeladen.')).closest('li')!
    const answers = within(invited).getByRole('group', { name: 'Deine Antwort' })
    expect(within(answers).getByRole('button', { name: 'Zusagen' })).toHaveAttribute(
      'aria-pressed',
      'false',
    )
    // A cancelled event and replies to one's own event offer no answer.
    const cancelled = screen.getByText('„Sommerfest“ wurde abgesagt.').closest('li')!
    expect(within(cancelled).queryByRole('group', { name: 'Deine Antwort' })).toBeNull()
    const replied = screen.getByText(/Für „Retro“/).closest('li')!
    expect(within(replied).queryByRole('group', { name: 'Deine Antwort' })).toBeNull()

    await user.click(within(answers).getByRole('button', { name: 'Vielleicht' }))
    await waitFor(() => expect(api.find('POST', '/api/events/ev-1/response')).toHaveLength(1))
    expect(api.find('POST', '/api/events/ev-1/response')[0]!.body).toEqual({
      response: 'tentative',
      version: 7,
    })
  })

  test('an event that moved since the entry is not answered blindly', async () => {
    const api = mockApi({
      ...shellRoutes(makeMe([])),
      'GET /api/activity': page([calendarEntry('invitation', { id: 'ev-1' })]),
      'GET /api/events/ev-1': makeEvent({
        id: 'ev-1',
        starts_at: '2026-11-24T09:00:00Z',
        ends_at: '2026-11-24T10:00:00Z',
      }),
    })
    const { user } = await renderApp('/activity')
    const invited = (await screen.findByText('Du bist zu „Planung“ eingeladen.')).closest('li')!
    await user.click(within(invited).getByRole('button', { name: 'Zusagen' }))
    expect(
      await screen.findByText(
        'Der Termin hat sich inzwischen geändert. Prüfe die neue Zeit und antworte dann erneut.',
      ),
    ).toBeInTheDocument()
    expect(api.find('POST', '/api/events/ev-1/response')).toHaveLength(0)
  })
})

describe('activity entries of M10 (reminders)', () => {
  test('a reminder names the event and the occurrence it reminds of; a private one only its time', async () => {
    mockApi({
      ...shellRoutes(makeMe([])),
      'GET /api/activity': page([
        calendarEntry('event_reminder', {
          title: 'Jour fixe',
          response: null,
          occurs_at: '2026-11-30T09:00:00Z',
        }),
        calendarEntry('event_reminder', {
          id: 'ev-private',
          title: null,
          response: null,
          redacted: true,
          occurs_at: '2026-12-07T09:00:00Z',
        }),
      ]),
    })
    await renderApp('/activity')
    const soon = (await screen.findByText('„Jour fixe“ beginnt bald.')).closest('li')!
    expect(soon).toHaveTextContent('30.11.2026')
    expect(soon).not.toHaveTextContent('23.11.2026')
    expect(soon).not.toHaveTextContent('Deine Antwort')
    const hidden = screen.getByText('Ein privater Termin beginnt bald.').closest('li')!
    expect(hidden).toHaveTextContent('07.12.2026')
    expect(hidden).not.toHaveTextContent('Planung')
  })
})

describe('activity entries of M10 (an all-day reminder)', () => {
  afterEach(() => {
    vi.unstubAllEnvs()
  })

  test('names the occurrence’s day as it floats, in any zone of the browser', async () => {
    vi.stubEnv('TZ', 'America/New_York') // west of the day's 00:00 UTC
    mockApi({
      ...shellRoutes(makeMe([])),
      'GET /api/activity': page([
        calendarEntry('event_reminder', {
          title: 'Betriebsausflug',
          all_day: true,
          starts_at: '2026-11-24T00:00:00Z',
          ends_at: '2026-11-25T00:00:00Z',
          response: null,
          occurs_at: '2026-11-24T00:00:00Z',
        }),
      ]),
    })
    await renderApp('/activity')
    const soon = (await screen.findByText('„Betriebsausflug“ beginnt bald.')).closest('li')!
    expect(soon).toHaveTextContent('24.11.2026')
    expect(soon).not.toHaveTextContent('23.11.2026')
  })
})

describe('activity entries of M10 (a paused subscription)', () => {
  test('names the subscription by its host, never its address, and no author', async () => {
    mockApi({
      ...shellRoutes(makeMe([])),
      'GET /api/activity': page([
        makeActivity({
          reason: 'calendar_paused',
          conversation: null,
          message_id: null,
          author: null,
          snippet: '',
          calendar_subscription: {
            id: 'sub-1',
            calendar_id: 'cal-1',
            space_id: 'space-1',
            host: 'feiertage.example.org',
            paused: true,
          },
        }),
      ]),
    })
    await renderApp('/activity')
    const entry = (
      await screen.findByText(
        'Das Kalender-Abo von feiertage.example.org ist pausiert: Fünf Abrufe nacheinander sind gescheitert.',
      )
    ).closest('li')!
    expect(entry).not.toHaveTextContent('Unbekannt')
  })
})
