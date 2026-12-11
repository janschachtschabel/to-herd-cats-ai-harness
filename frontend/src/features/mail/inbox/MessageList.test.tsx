import { screen, waitFor } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import { apiError, makeMe, mockApi, page } from '@/test/api'
import { makeListedMail } from '@/test/mail'
import { renderWithRouter } from '@/test/withRouter'
import { MessageList } from './MessageList'

const INBOX = '/api/mailboxes/box-1/messages'

function api(answer: object) {
  return mockApi({ 'GET /api/auth/me': makeMe(['mail.connect']), [`GET ${INBOX}`]: answer })
}

const list = (onOpen = vi.fn(), q = '') => (
  <MessageList mailboxId="box-1" q={q} selected={null} onOpen={onOpen} />
)

describe('the inbox', () => {
  test('loading while the server is asked', async () => {
    api(() => new Promise(() => undefined))
    await renderWithRouter(list())
    expect(await screen.findByRole('status')).toBeInTheDocument()
  })

  test('the mails with sender and subject', async () => {
    api(page([makeListedMail()]))
    await renderWithRouter(list())
    expect(await screen.findByRole('button', { name: /Bob Beispiel.*Angebot/ })).toBeInTheDocument()
  })

  test('empty', async () => {
    api(page([]))
    await renderWithRouter(list())
    expect(await screen.findByText('Keine Mails im Posteingang.')).toBeInTheDocument()
  })

  test('an error says so and can be asked again by hand', async () => {
    const mocked = api(apiError(502, 'mail.unavailable', 'x', { part: 'imap' }))
    const { user } = await renderWithRouter(list())
    expect(
      await screen.findByText('Der Mailserver ist gerade nicht zu erreichen.'),
    ).toBeInTheDocument()
    expect(mocked.find('GET', INBOX)).toHaveLength(1)
    await user.click(screen.getByRole('button', { name: 'Erneut versuchen' }))
    await waitFor(() => expect(mocked.find('GET', INBOX)).toHaveLength(2))
  })

  test('her own limit (429) is said in words', async () => {
    api(apiError(429, 'mail.limited'))
    await renderWithRouter(list())
    expect(await screen.findByText(/sehr oft beim Mailserver nachgefragt/)).toBeInTheDocument()
  })

  test('a server that does not answer now is said in words', async () => {
    api(apiError(503, 'mail.backing_off'))
    await renderWithRouter(list())
    expect(await screen.findByText(/Der Mailserver antwortet gerade nicht/)).toBeInTheDocument()
  })

  test('„Weitere laden“ asks for the next page', async () => {
    const mocked = api((call: { query: URLSearchParams }) =>
      call.query.get('cursor')
        ? page([makeListedMail({ remote_id: '7-2', subject: 'Zweite' })])
        : page([makeListedMail()], 'next'),
    )
    const { user } = await renderWithRouter(list())
    await user.click(await screen.findByRole('button', { name: 'Mehr laden' }))
    expect(await screen.findByRole('button', { name: /Zweite/ })).toBeInTheDocument()
    expect(mocked.find('GET', INBOX)[1]!.query.get('cursor')).toBe('next')
  })

  test('arrow keys, Home and End move between the mails; Enter opens one', async () => {
    api(
      page([
        makeListedMail({ remote_id: '1', subject: 'Eins' }),
        makeListedMail({ remote_id: '2', subject: 'Zwei' }),
        makeListedMail({ remote_id: '3', subject: 'Drei' }),
      ]),
    )
    const onOpen = vi.fn()
    const { user } = await renderWithRouter(list(onOpen))
    const first = await screen.findByRole('button', { name: /Eins/ })
    first.focus()
    await user.keyboard('{ArrowDown}')
    expect(screen.getByRole('button', { name: /Zwei/ })).toHaveFocus()
    await user.keyboard('{End}')
    expect(screen.getByRole('button', { name: /Drei/ })).toHaveFocus()
    await user.keyboard('{ArrowUp}')
    await user.keyboard('{Enter}')
    expect(onOpen).toHaveBeenCalledWith('2')
    await user.keyboard('{Home}')
    expect(first).toHaveFocus()
  })
})
