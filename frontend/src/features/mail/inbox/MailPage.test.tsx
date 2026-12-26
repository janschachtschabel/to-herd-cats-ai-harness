import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeListedMail, makeMail, makeMailbox } from '@/test/mail'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const team = makeSpace({ id: 'space-1', name: 'Vertrieb', my_role: 'viewer' })
const own = makeMailbox()
const teamBox = makeMailbox({
  id: 'box-2',
  label: 'Vertrieb',
  ownership: 'space',
  space_id: 'space-1',
  address: 'vertrieb@example.com',
})

function api(
  permissions: Parameters<typeof makeMe>[0],
  mailboxes: object[],
  extra: Record<string, unknown> = {},
) {
  return mockApi({
    ...shellRoutes(makeMe(permissions), [team]),
    'GET /api/spaces/:id': team,
    'GET /api/mailboxes': page(mailboxes),
    'GET /api/mailboxes/:id/messages': page([
      makeListedMail(),
      makeListedMail({ remote_id: '7-2', subject: 'Rechnung' }),
    ]),
    'GET /api/mailboxes/:id/messages/:remote': makeMail(),
    ...extra,
  })
}

describe('the mail page', () => {
  test('no menu item without a mailbox she reads', async () => {
    const mocked = api(['mail.connect'], [])
    await renderApp('/')
    await waitFor(() => expect(mocked.find('GET', '/api/mailboxes').length).toBeGreaterThan(0))
    const nav = await screen.findByRole('navigation', { name: 'Hauptnavigation' })
    expect(within(nav).queryByRole('link', { name: 'E-Mail' })).toBeNull()
  })

  test('her own mailbox while she may not connect is not read; a team one is', async () => {
    api([], [own, teamBox])
    await renderApp('/mail')
    const nav = await screen.findByRole('navigation', { name: 'Hauptnavigation' })
    expect(await within(nav).findByRole('link', { name: 'E-Mail' })).toBeInTheDocument()
    expect(await screen.findByRole('button', { name: /Angebot/ })).toBeInTheDocument()
    // One mailbox only (the team's): no chooser; a viewer writes no mail.
    expect(screen.queryByLabelText('Postfach')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Neue Mail' })).toBeNull()
  })

  test('the list is worked from the keyboard and opens a mail into the address', async () => {
    const mocked = api(['mail.connect'], [own])
    const { user, router } = await renderApp('/mail')
    const first = await screen.findByRole('button', { name: /Angebot/ })
    first.focus()
    await user.keyboard('{ArrowDown}')
    expect(screen.getByRole('button', { name: /Rechnung/ })).toHaveFocus()
    await user.keyboard('{Home}')
    expect(first).toHaveFocus()
    await user.keyboard('{Enter}')
    await waitFor(() => expect(router.state.location.search).toMatchObject({ mail: '7-1' }))
    expect(await screen.findByText(/anbei das Angebot/)).toBeInTheDocument()
    expect(mocked.find('GET', '/api/mailboxes/box-1/messages/7-1')).toHaveLength(1)
  })

  test('inbox and drafts are tabs; a new mail is the main action of the page', async () => {
    api(['mail.connect'], [own], { 'GET /api/mailboxes/:id/drafts': page([]) })
    const { user, router } = await renderApp('/mail')
    const tabs = await screen.findByRole('navigation', { name: 'Ansichten des Postfachs' })
    expect(within(tabs).getByRole('link', { name: 'Posteingang' })).toHaveAttribute(
      'aria-current',
      'page',
    )
    expect(screen.getByRole('button', { name: 'Neue Mail' })).toBeInTheDocument()
    await user.click(within(tabs).getByRole('link', { name: 'Entwürfe' }))
    await waitFor(() => expect(router.state.location.search).toMatchObject({ view: 'drafts' }))
  })

  test('without any mailbox the page says where to connect one', async () => {
    api(['mail.connect'], [])
    await renderApp('/mail')
    expect(await screen.findByRole('link', { name: 'Zum Profil' })).toBeInTheDocument()
  })

  test('who may not connect one is told why, not sent to a profile without the section', async () => {
    api([], [])
    await renderApp('/mail')
    expect(await screen.findByText(/E-Mail ist .*ausgeschaltet/)).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Zum Profil' })).toBeNull()
  })
})
