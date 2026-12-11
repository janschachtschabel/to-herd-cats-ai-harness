import { screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest'
import { apiError, type Call } from '@/test/api'
import { availabilityApi } from '@/test/availability'
import { renderApp } from '@/test/render'
import { dayStart } from '../dates'

const ZONE = 'Europe/Berlin'
const FREE = { 'POST /api/calendar/freebusy': { people: [], not_computable: [] } }

beforeEach(() => {
  localStorage.clear()
  // The day searched (19 November) is still to come.
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-11-18T12:00:00Z'))
})
afterEach(() => vi.useRealTimers())

async function openFindTime() {
  const view = await renderApp('/calendar?date=2026-11-19')
  await view.user.click(await screen.findByRole('button', { name: 'Neuer Termin' }))
  const dialog = await screen.findByRole('dialog', { name: 'Neuer Termin' })
  await view.user.click(within(dialog).getByRole('button', { name: 'Zeit finden' }))
  const find = await screen.findByRole('dialog', { name: 'Zeit finden' })
  return { ...view, dialog, find }
}

describe('find time', () => {
  test('searches the working hours for everyone; a picked slot becomes the event’s time', async () => {
    const api = availabilityApi({
      ...FREE,
      'POST /api/calendar/free-slots': (call: Call) => {
        const body = call.body as { cursor: string | null }
        return body.cursor
          ? { items: [], next_cursor: null, not_considered: [] }
          : {
              items: [
                { start: '2026-11-20T10:00:00Z', end: '2026-11-20T11:00:00Z' },
                { start: '2026-11-23T08:00:00Z', end: '2026-11-23T09:00:00Z' },
              ],
              next_cursor: 'c2',
              not_considered: [],
            }
      },
    })
    const { user, dialog, find } = await openFindTime()
    expect(within(find).getByLabelText('Dauer in Minuten')).toHaveValue(60)
    await user.click(within(find).getByRole('button', { name: 'Suchen' }))
    const slots = await within(find).findByRole('list', { name: 'Vorschläge' })
    const options = within(slots).getAllByRole('button')
    expect(options[0]).toHaveTextContent('11:00–12:00')
    expect(api.find('POST', '/api/calendar/free-slots')[0]!.body).toEqual({
      people: ['user-me'],
      start: dayStart('2026-11-19', ZONE),
      end: dayStart('2026-12-03', ZONE),
      duration_minutes: 60,
      hours: { days: [1, 2, 3, 4, 5], start: '09:00', end: '17:00' },
      time_zone: ZONE,
      limit: 10,
      cursor: null,
    })
    await user.click(within(find).getByRole('button', { name: 'Weitere Vorschläge' }))
    await waitFor(() =>
      expect(
        (api.find('POST', '/api/calendar/free-slots')[1]!.body as { cursor: string }).cursor,
      ).toBe('c2'),
    )
    await user.click(within(slots).getAllByRole('button')[1]!)
    await waitFor(() => expect(screen.queryByRole('dialog', { name: 'Zeit finden' })).toBeNull())
    expect(within(dialog).getByLabelText('Beginnt am')).toHaveValue('2026-11-23')
    expect(within(dialog).getByLabelText('Beginnt um')).toHaveValue('09:00')
    expect(within(dialog).getByLabelText('Endet um')).toHaveValue('10:00')
  })

  test('a duration off the 5-minute grid is refused before asking', async () => {
    const api = availabilityApi(FREE)
    const { user, find } = await openFindTime()
    const duration = within(find).getByLabelText('Dauer in Minuten')
    await user.clear(duration)
    await user.type(duration, '47')
    await user.click(within(find).getByRole('button', { name: 'Suchen' }))
    expect(await within(find).findByText(/Vielfaches von 5 Minuten/)).toBeInTheDocument()
    expect(api.find('POST', '/api/calendar/free-slots')).toHaveLength(0)
  })

  test('a range that is over is said so, and not asked', async () => {
    vi.setSystemTime(new Date('2026-12-10T12:00:00Z'))
    const api = availabilityApi(FREE)
    const { user, find } = await openFindTime()
    await user.click(within(find).getByRole('button', { name: 'Suchen' }))
    expect(await within(find).findByText(/schon vorbei/)).toBeInTheDocument()
    expect(api.find('POST', '/api/calendar/free-slots')).toHaveLength(0)
  })

  test('weekends on, people not considered named, nothing free said, 429 hinted', async () => {
    let limited = false
    const api = availabilityApi({
      ...FREE,
      'POST /api/calendar/free-slots': () =>
        limited
          ? apiError(429, 'calendar.freebusy_limited')
          : { items: [], next_cursor: null, not_considered: ['user-me'] },
    })
    const { user, find } = await openFindTime()
    await user.click(within(find).getByRole('checkbox', { name: 'Auch am Wochenende' }))
    await user.click(within(find).getByRole('button', { name: 'Suchen' }))
    expect(await within(find).findByText(/Keine gemeinsame freie Zeit/)).toBeInTheDocument()
    expect(within(find).getByText(/Nicht berücksichtigt/)).toHaveTextContent('Du')
    expect(
      (api.find('POST', '/api/calendar/free-slots')[0]!.body as { hours: { days: number[] } }).hours
        .days,
    ).toEqual([1, 2, 3, 4, 5, 6, 7])
    limited = true
    await user.clear(within(find).getByLabelText('Dauer in Minuten'))
    await user.type(within(find).getByLabelText('Dauer in Minuten'), '30')
    await user.click(within(find).getByRole('button', { name: 'Suchen' }))
    expect(await within(find).findByText(/höchstens 60 Mal in 10 Minuten/)).toBeInTheDocument()
  })

  test('each press of „Suchen“ asks again, also with the same values', async () => {
    const api = availabilityApi({
      ...FREE,
      'POST /api/calendar/free-slots': { items: [], next_cursor: null, not_considered: [] },
    })
    const { user, find } = await openFindTime()
    await user.click(within(find).getByRole('button', { name: 'Suchen' }))
    await within(find).findByText(/Keine gemeinsame freie Zeit/)
    await user.click(within(find).getByRole('button', { name: 'Suchen' }))
    await waitFor(() => expect(api.find('POST', '/api/calendar/free-slots')).toHaveLength(2))
  })
})
