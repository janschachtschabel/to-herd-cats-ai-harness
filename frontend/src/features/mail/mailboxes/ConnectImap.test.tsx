import { screen, waitFor } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import { apiError, makeMe, mockApi, page } from '@/test/api'
import { makeMailbox } from '@/test/mail'
import { renderWithRouter } from '@/test/withRouter'
import { ConnectImap } from './ConnectImap'

function api(extra: Record<string, unknown> = {}) {
  return mockApi({
    'GET /api/auth/me': makeMe(['mail.connect']),
    'GET /api/mailboxes': page([]),
    ...extra,
  })
}

const noop = () => undefined

describe('connecting an IMAP mailbox', () => {
  test('editing, the password field starts empty and nothing stored comes back', async () => {
    api()
    await renderWithRouter(<ConnectImap mailbox={makeMailbox()} onDone={noop} onCancel={noop} />)
    const password = await screen.findByLabelText('Passwort')
    expect(password).toHaveValue('')
    expect(password).toHaveAttribute('type', 'password')
    expect(password).toHaveAttribute('autocomplete', 'new-password')
    expect(screen.getByLabelText('IMAP-Server')).toHaveValue('imap.example.com')
  })

  test('the security follows a well-known port and can be changed after', async () => {
    api()
    const { user } = await renderWithRouter(<ConnectImap onDone={noop} onCancel={noop} />)
    const port = await screen.findByLabelText('IMAP-Port')
    const [imapSecurity] = screen.getAllByLabelText('Sicherung')
    expect(imapSecurity).toHaveValue('tls')
    await user.clear(port)
    await user.type(port, '143')
    expect(imapSecurity).toHaveValue('starttls')
    await user.selectOptions(imapSecurity!, 'tls')
    expect(imapSecurity).toHaveValue('tls')
    await user.clear(port)
    await user.type(port, '1143')
    expect(imapSecurity).toHaveValue('tls')
  })

  test('a new server needs the password again before anything is sent', async () => {
    const mocked = api({ 'PATCH /api/mailboxes/:id': makeMailbox({ version: 2 }) })
    const done = vi.fn()
    const { user } = await renderWithRouter(
      <ConnectImap mailbox={makeMailbox()} onDone={done} onCancel={noop} />,
    )
    const host = await screen.findByLabelText('IMAP-Server')
    await user.clear(host)
    await user.type(host, 'mail.example.net')
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    expect(
      await screen.findByText(
        'Für einen neuen Server, Port oder eine neue Sicherung gib das Passwort erneut ein.',
      ),
    ).toBeInTheDocument()
    expect(mocked.find('PATCH', '/api/mailboxes/box-1')).toHaveLength(0)
    await user.type(screen.getByLabelText('Passwort'), 'geheim')
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(done).toHaveBeenCalled())
    expect(mocked.find('PATCH', '/api/mailboxes/box-1')[0]!.body).toMatchObject({
      imap_host: 'mail.example.net',
      smtp_host: 'smtp.example.com', // the password goes to the servers shown
      password: 'geheim',
      version: 1,
    })
  })

  test('a new label alone is sent without a password', async () => {
    const mocked = api({ 'PATCH /api/mailboxes/:id': makeMailbox({ version: 2 }) })
    const { user } = await renderWithRouter(
      <ConnectImap mailbox={makeMailbox()} onDone={noop} onCancel={noop} />,
    )
    const label = await screen.findByLabelText('Name (optional)')
    await user.clear(label)
    await user.type(label, 'Büro')
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await waitFor(() =>
      expect(mocked.find('PATCH', '/api/mailboxes/box-1')[0]?.body).toEqual({
        label: 'Büro',
        version: 1,
      }),
    )
  })

  test('a refusal is said in words and names the server that refused', async () => {
    api({
      'POST /api/mailboxes': apiError(422, 'mail.auth_failed', 'refused', { part: 'smtp' }),
    })
    const { user } = await renderWithRouter(<ConnectImap onDone={noop} onCancel={noop} />)
    await user.type(await screen.findByLabelText('Adresse'), 'ada@example.com')
    await user.type(screen.getByLabelText('Passwort'), 'geheim')
    await user.type(screen.getByLabelText('IMAP-Server'), 'imap.example.com')
    await user.type(screen.getByLabelText('SMTP-Server'), 'smtp.example.com')
    await user.click(screen.getByRole('button', { name: 'Verbinden' }))
    expect(
      await screen.findByText(
        'Beim SMTP-Server: Der Server hat Benutzername oder Passwort abgelehnt.',
      ),
    ).toBeInTheDocument()
  })

  test('connecting sends the form as the API takes it', async () => {
    const mocked = api({
      'POST /api/mailboxes': { mailbox: makeMailbox(), authorization_url: null },
    })
    const done = vi.fn()
    const { user } = await renderWithRouter(<ConnectImap onDone={done} onCancel={noop} />)
    await user.click(await screen.findByRole('button', { name: 'Verbinden' }))
    expect(screen.getAllByText('Bitte ausfüllen.').length).toBeGreaterThan(0)
    expect(mocked.find('POST', '/api/mailboxes')).toHaveLength(0)
    await user.type(screen.getByLabelText('Adresse'), 'ada@example.com')
    await user.type(screen.getByLabelText('Passwort'), 'geheim')
    await user.type(screen.getByLabelText('IMAP-Server'), 'imap.example.com')
    await user.type(screen.getByLabelText('SMTP-Server'), 'smtp.example.com')
    await user.click(screen.getByRole('button', { name: 'Verbinden' }))
    await waitFor(() => expect(done).toHaveBeenCalled())
    expect(mocked.find('POST', '/api/mailboxes')[0]!.body).toEqual({
      kind: 'imap',
      address: 'ada@example.com',
      label: null,
      username: null,
      password: 'geheim',
      imap_host: 'imap.example.com',
      imap_port: 993,
      imap_security: 'tls',
      smtp_host: 'smtp.example.com',
      smtp_port: 465,
      smtp_security: 'tls',
      file_sent: true,
    })
  })
})
