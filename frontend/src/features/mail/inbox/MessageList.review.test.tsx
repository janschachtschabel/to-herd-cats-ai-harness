import { screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { makeMe, mockApi, page } from '@/test/api'
import { makeListedMail } from '@/test/mail'
import { renderWithRouter } from '@/test/withRouter'
import { MessageList } from './MessageList'

/** Review M11 task 16, R16-3: plan decision 12, "Absender erscheinen immer mit Adresse,
 *  nie nur mit Namen". The inbox and the search list show a sender's display name
 *  alone (anyone may call herself "IT-Support"); only the opened mail adds the address. */
test('a listed mail names its sender with the address, never the name alone', async () => {
  mockApi({
    'GET /api/auth/me': makeMe(['mail.connect']),
    'GET /api/mailboxes/box-1/messages': page([
      makeListedMail({ sender: { name: 'IT-Support', address: 'someone@elsewhere.example' } }),
    ]),
  })
  await renderWithRouter(<MessageList mailboxId="box-1" q="" selected={null} onOpen={() => {}} />)
  const row = await screen.findByRole('button', { name: /IT-Support/ })
  expect(row).toHaveTextContent('someone@elsewhere.example')
})
