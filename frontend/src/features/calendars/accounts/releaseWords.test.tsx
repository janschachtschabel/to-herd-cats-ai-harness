import { screen, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeCalendar } from '@/test/calendars'
import { makeAccount, makeLink } from '@/test/calendarSync'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const me = makeMe(['calendar.sync'], { id: 'user-me' })
const mine = makeSpace({ id: 'space-me', kind: 'personal', owner_user_id: 'user-me' })
const work = makeCalendar({
  id: 'cal-work',
  space_id: 'space-me',
  name: 'Arbeit',
  kind: 'external',
})

function releaseApi(account: Parameters<typeof makeAccount>[0]) {
  return mockApi({
    ...shellRoutes(me, [mine]),
    'GET /api/calendars': page([work]),
    'GET /api/calendar/accounts': page([makeAccount({ id: 'acc-1', ...account })]),
    'GET /api/calendar/accounts/:id/links': page([
      makeLink({ id: 'link-work', account_id: 'acc-1', calendar_id: 'cal-work' }),
    ]),
  })
}

/** Module review M10b, B-6/C-5: letting go says what happens at the provider since
 *  task 16, never that nothing changes there. */
describe('letting go says what happens at the calendar service (M10b-B-6, C-5)', () => {
  test('disconnecting a Google account with a target', async () => {
    releaseApi({ provider: 'google', origins: [], copy_link_id: 'link-work' })
    const { user } = await renderApp('/calendar/accounts')
    await user.click(await screen.findByRole('button', { name: 'Trennen …' }))
    const dialog = await screen.findByRole('dialog', { name: 'Konto trennen?' })
    expect(dialog).not.toHaveTextContent('ändert sich nichts')
    expect(dialog).toHaveTextContent('Deine Termine beim Kalenderdienst bleiben dort.')
    expect(dialog).toHaveTextContent('Der Zugang wird bei Google widerrufen.')
    expect(dialog).toHaveTextContent('Die Kopien deiner Einladungen')
    expect(dialog).toHaveTextContent('kommen dort nicht mehr an')
    expect(
      within(dialog).getByRole('radio', {
        name: /wer hier zu einem dieser Termine eingeladen ist/,
      }),
    ).toBeInTheDocument()
  })

  test('disconnecting a CalDAV account without a target names no Google and no copies', async () => {
    releaseApi({})
    const { user } = await renderApp('/calendar/accounts')
    await user.click(await screen.findByRole('button', { name: 'Trennen …' }))
    const dialog = await screen.findByRole('dialog', { name: 'Konto trennen?' })
    expect(dialog).not.toHaveTextContent('Google')
    expect(dialog).not.toHaveTextContent('Kopien')
  })

  test('unlinking the target for invitations says its copies go', async () => {
    releaseApi({ copy_link_id: 'link-work' })
    const { user } = await renderApp('/calendar/accounts')
    const row = await screen.findByRole('listitem', { name: 'Arbeit' })
    await user.click(within(row).getByRole('button', { name: 'Lösen …' }))
    const dialog = await screen.findByRole('dialog', { name: '„Arbeit“ lösen?' })
    expect(dialog).not.toHaveTextContent('ändert sich nichts')
    expect(dialog).toHaveTextContent('Seine Termine beim Kalenderdienst bleiben dort.')
    expect(dialog).toHaveTextContent('Er ist dein Ziel für Einladungen')
  })
})
