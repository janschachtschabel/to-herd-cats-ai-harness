import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page, type Call } from '@/test/api'
import { makeCalendar } from '@/test/calendars'
import { makeAccount, makeLink } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const syncing = makeMe(['calendar.sync'], { id: 'user-me' })
const mine = makeSpace({ id: 'space-me', kind: 'personal', owner_user_id: 'user-me' })
const calendars = [
  makeCalendar({ id: 'cal-work', space_id: 'space-me', name: 'Arbeit', kind: 'external' }),
  makeCalendar({ id: 'cal-home', space_id: 'space-me', name: 'Familie', kind: 'external' }),
  makeCalendar({ id: 'cal-hol', space_id: 'space-me', name: 'Feiertage', kind: 'external' }),
]
const links = [
  makeLink({ id: 'link-work', account_id: 'acc-1', calendar_id: 'cal-work', version: 2 }),
  makeLink({ id: 'link-home', account_id: 'acc-1', calendar_id: 'cal-home' }),
  makeLink({ id: 'link-hol', account_id: 'acc-1', calendar_id: 'cal-hol', mode: 'read_only' }),
]

function copyApi(
  { target = null, version = 3 }: { target?: string | null; version?: number } = {},
  extra: Record<string, unknown> = {},
  me = syncing,
) {
  return mockApi({
    ...shellRoutes(me, [mine]),
    'GET /api/calendars': page(calendars),
    'GET /api/calendar/accounts': page([
      makeAccount({ id: 'acc-1', copy_link_id: target, version }),
    ]),
    'GET /api/calendar/accounts/:id/links': page(links),
    ...extra,
  })
}

async function target() {
  const account = await screen.findByRole('region', { name: /dav\.example\.com/ })
  return within(account).findByRole('group', { name: 'Ziel für Einladungen' })
}

describe('the target for invitations', () => {
  test('offers the two-way calendars and none, says what it does and names the version', async () => {
    const api = copyApi(
      { target: 'link-work' },
      {
        'PUT /api/calendar/accounts/:id/copy-target': (call: Call) =>
          makeAccount({
            id: 'acc-1',
            copy_link_id: (call.body as { link_id: string | null }).link_id,
            version: 4,
          }),
      },
    )
    const { user } = await renderApp('/calendar/accounts')
    const group = await target()
    expect(within(group).getByText(/Eine Kopie jedes Termins, den du organisierst/)).toBeVisible()
    const choice = within(group).getByRole('combobox', { name: 'Ziel für Einladungen' })
    await waitFor(() =>
      expect(
        within(choice)
          .getAllByRole('option')
          .map((o) => o.textContent),
      ).toEqual(['keins', 'Arbeit', 'Familie']),
    )
    expect(choice).toHaveValue('link-work')
    expect(within(group).queryByRole('button', { name: 'Übernehmen' })).toBeNull()
    await user.selectOptions(choice, 'Familie')
    await user.click(within(group).getByRole('button', { name: 'Übernehmen' }))
    await waitFor(() =>
      expect(api.find('PUT', '/api/calendar/accounts/acc-1/copy-target')[0]?.body).toEqual({
        link_id: 'link-home',
        version: 3,
      }),
    )
  })

  // Module review M10b, A-5: a two-way link too large or gone is neither read nor sent,
  // so it is no target; the stored one still shows what is stored.
  test('a two-way calendar too large or gone is offered only while it is the target', async () => {
    const odd = [
      { ...links[0]!, state: 'too_large' as const },
      { ...links[1]!, state: 'gone' as const },
      links[2]!,
    ]
    copyApi({ target: 'link-home' }, { 'GET /api/calendar/accounts/:id/links': page(odd) })
    await renderApp('/calendar/accounts')
    const choice = within(await target()).getByRole('combobox', { name: 'Ziel für Einladungen' })
    await waitFor(() =>
      expect(
        within(choice)
          .getAllByRole('option')
          .map((o) => o.textContent),
      ).toEqual(['keins', 'Familie']),
    )
  })

  test('a stale version reloads the account and keeps her choice', async () => {
    let version = 3
    const api = copyApi(
      {},
      {
        'GET /api/calendar/accounts': () =>
          page([makeAccount({ id: 'acc-1', copy_link_id: null, version })]),
        'PUT /api/calendar/accounts/:id/copy-target': (call: Call) => {
          if ((call.body as { version: number }).version === 3) {
            version = 5
            return apiError(409, 'calendar_sync.account_version_conflict', undefined, {
              current_version: 5,
            })
          }
          return makeAccount({ id: 'acc-1', copy_link_id: 'link-work', version: 6 })
        },
      },
    )
    const { user } = await renderApp('/calendar/accounts')
    const group = await target()
    const choice = within(group).getByRole('combobox', { name: 'Ziel für Einladungen' })
    await within(choice).findByRole('option', { name: 'Arbeit' })
    await user.selectOptions(choice, 'Arbeit')
    await user.click(within(group).getByRole('button', { name: 'Übernehmen' }))
    expect(await within(group).findByText(/inzwischen geändert/)).toBeInTheDocument()
    await waitFor(() => expect(api.find('GET', '/api/calendar/accounts').length).toBeGreaterThan(1))
    expect(choice).toHaveValue('link-work')
    await user.click(within(group).getByRole('button', { name: 'Übernehmen' }))
    await waitFor(() =>
      expect(api.find('PUT', '/api/calendar/accounts/acc-1/copy-target')[1]?.body).toEqual({
        link_id: 'link-work',
        version: 5,
      }),
    )
  })

  test.each([
    [422, 'calendar_sync.copy_target_invalid', /nur in einen Kalender dieses Kontos/],
    [409, 'calendar_sync.copy_target_not_two_way', /in beide Richtungen abgeglichen wird/],
    [404, 'calendar_sync.account_not_found', /Dieses Kalenderkonto gibt es nicht/],
  ])('a refusal %s %s is worded', async (status, code, text) => {
    copyApi({}, { 'PUT /api/calendar/accounts/:id/copy-target': apiError(status, code) })
    const { user } = await renderApp('/calendar/accounts')
    const group = await target()
    const choice = within(group).getByRole('combobox', { name: 'Ziel für Einladungen' })
    await within(choice).findByRole('option', { name: 'Arbeit' })
    await user.selectOptions(choice, 'Arbeit')
    await user.click(within(group).getByRole('button', { name: 'Übernehmen' }))
    expect(await within(group).findByRole('alert')).toHaveTextContent(text)
  })

  test('without calendar.sync she sees the target and may only clear it', async () => {
    const api = copyApi(
      { target: 'link-work' },
      {
        'PUT /api/calendar/accounts/:id/copy-target': makeAccount({
          id: 'acc-1',
          copy_link_id: null,
          version: 4,
        }),
      },
      makeMe([], { id: 'user-me' }),
    )
    const { user } = await renderApp('/calendar/accounts')
    const group = await target()
    expect(within(group).queryByRole('combobox')).toBeNull()
    expect(await within(group).findByText('Arbeit')).toBeInTheDocument()
    await user.click(within(group).getByRole('button', { name: 'Ziel entfernen' }))
    await waitFor(() =>
      expect(api.find('PUT', '/api/calendar/accounts/acc-1/copy-target')[0]?.body).toEqual({
        link_id: null,
        version: 3,
      }),
    )
  })

  test('without calendar.sync and no target nothing is offered', async () => {
    copyApi({}, {}, makeMe([], { id: 'user-me' }))
    await renderApp('/calendar/accounts')
    const group = await target()
    expect(within(group).getByText('keins')).toBeInTheDocument()
    expect(within(group).queryByRole('button')).toBeNull()
  })

  test('a link leaving two-way reloads the account, whose target the server cleared', async () => {
    const api = copyApi(
      { target: 'link-work' },
      {
        'PATCH /api/calendar/links/:id': makeLink({
          id: 'link-work',
          account_id: 'acc-1',
          calendar_id: 'cal-work',
          mode: 'read_only',
          version: 3,
        }),
      },
    )
    const { user } = await renderApp('/calendar/accounts')
    await target()
    const before = api.find('GET', '/api/calendar/accounts').length
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    await user.selectOptions(
      within(row).getByRole('combobox', { name: 'Abgleich für Arbeit' }),
      'read_only',
    )
    const ask = await screen.findByRole('alertdialog', { name: 'Nur noch lesen?' })
    await user.click(within(ask).getByRole('button', { name: 'Umstellen' }))
    await waitFor(() =>
      expect(api.find('GET', '/api/calendar/accounts').length).toBeGreaterThan(before),
    )
  })

  test('a mode change the server refuses for the target keeps the mode and says so', async () => {
    // Task 16 refuses moving the current target off two-way (409
    // `calendar_sync.copy_target_mode`, its texts come with it): worded, else generic.
    copyApi(
      { target: 'link-work' },
      { 'PATCH /api/calendar/links/:id': apiError(409, 'calendar_sync.copy_target_mode') },
    )
    const { user } = await renderApp('/calendar/accounts')
    await target()
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    const mode = within(row).getByRole('combobox', { name: 'Abgleich für Arbeit' })
    await user.selectOptions(mode, 'read_only')
    const ask = await screen.findByRole('alertdialog', { name: 'Nur noch lesen?' })
    await user.click(within(ask).getByRole('button', { name: 'Umstellen' }))
    expect(await within(ask).findByRole('alert')).toBeInTheDocument()
    expect(mode).toHaveValue('two_way')
  })
})
