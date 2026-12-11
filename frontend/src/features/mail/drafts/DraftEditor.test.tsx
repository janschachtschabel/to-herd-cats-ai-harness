import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import { apiError, makeMe, mockApi } from '@/test/api'
import { makeDraft, makeMailbox } from '@/test/mail'
import { renderWithRouter } from '@/test/withRouter'
import type { Draft } from '../queries'
import { DraftEditor } from './DraftEditor'

const DRAFT = '/api/mail/drafts/draft-1'

function api(draft: Draft | (() => unknown), extra: Record<string, unknown> = {}) {
  return mockApi({
    'GET /api/auth/me': makeMe(['mail.connect']),
    'GET /api/mailboxes/:id/drafts': { items: [], next_cursor: null },
    [`GET ${DRAFT}`]: draft,
    ...extra,
  })
}

const editor = () => <DraftEditor draftId="draft-1" mailbox={makeMailbox()} onGone={vi.fn()} />

describe('a draft', () => {
  test('sending asks first and names exactly the recipients the saved draft holds', async () => {
    const saved = makeDraft({
      version: 2,
      to: [{ name: 'Carla', address: 'carla@example.org' }],
      cc: [{ name: '', address: 'chef@example.org' }],
    })
    const mocked = api(makeDraft(), {
      [`PATCH ${DRAFT}`]: saved,
      [`POST ${DRAFT}/send`]: makeDraft({ ...saved, state: 'sent', version: 3 }),
    })
    const { user } = await renderWithRouter(editor())
    const to = await screen.findByLabelText('An')
    await user.clear(to)
    await user.type(to, 'Carla <carla@example.org>')
    await user.type(screen.getByLabelText('Kopie'), 'chef@example.org')
    await user.click(screen.getByRole('button', { name: 'Senden …' }))
    const dialog = await screen.findByRole('dialog', { name: 'Mail senden?' })
    expect(within(dialog).getByText(/von ada@example.com/)).toBeInTheDocument()
    expect(within(dialog).getByRole('list', { name: 'An' })).toHaveTextContent(
      'Carla <carla@example.org>',
    )
    expect(within(dialog).getByRole('list', { name: 'Kopie' })).toHaveTextContent(
      'chef@example.org',
    )
    expect(mocked.find('POST', `${DRAFT}/send`)).toHaveLength(0)
    await user.click(within(dialog).getByRole('button', { name: 'Jetzt senden' }))
    await waitFor(() => expect(mocked.find('POST', `${DRAFT}/send`)).toHaveLength(1))
    expect(mocked.find('POST', `${DRAFT}/send`)[0]!.body).toEqual({ version: 2 })
    expect(mocked.find('PATCH', DRAFT)[0]!.body).toMatchObject({
      to: [{ name: 'Carla', address: 'carla@example.org' }],
      cc: [{ name: '', address: 'chef@example.org' }],
      version: 1,
    })
  })

  test('a conflict loads the new version and keeps what she typed', async () => {
    let round = 0
    const mocked = api(
      () => (round === 0 ? makeDraft() : makeDraft({ version: 4, subject: 'Von anderswo' })),
      {
        [`PATCH ${DRAFT}`]: () => {
          round++
          return round === 1
            ? apiError(409, 'mail.draft_version_conflict')
            : makeDraft({ version: 5 })
        },
      },
    )
    const { user } = await renderWithRouter(editor())
    const text = await screen.findByLabelText('Text')
    await user.clear(text)
    await user.type(text, 'Meine Antwort')
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    expect(await screen.findByText(/Der Entwurf wurde inzwischen geändert/)).toBeInTheDocument()
    expect(screen.getByLabelText('Text')).toHaveValue('Meine Antwort')
    await waitFor(() => expect(mocked.find('GET', DRAFT).length).toBeGreaterThan(1))
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(mocked.find('PATCH', DRAFT)).toHaveLength(2))
    expect(mocked.find('PATCH', DRAFT)[1]!.body).toMatchObject({
      text: 'Meine Antwort',
      version: 4,
    })
  })

  test('an unknown outcome offers only sending again, with a warning', async () => {
    const mocked = api(makeDraft({ state: 'unknown', last_code: 'mail.timeout' }), {
      [`POST ${DRAFT}/resend`]: makeDraft({ state: 'sent', version: 2 }),
    })
    const { user } = await renderWithRouter(editor())
    expect(await screen.findByText(/Ob die Mail hinausging, ist unbekannt/)).toBeInTheDocument()
    expect(screen.getByText(/nicht rechtzeitig geantwortet/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Senden …' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Speichern' })).toBeNull()
    expect(screen.getByLabelText('Text')).toBeDisabled()
    await user.click(screen.getByRole('button', { name: 'Erneut senden …' }))
    const dialog = await screen.findByRole('dialog', { name: 'Mail erneut senden?' })
    expect(within(dialog).getByText(/kann sie zweimal ankommen/)).toBeInTheDocument()
    await user.click(within(dialog).getByRole('button', { name: 'Jetzt senden' }))
    await waitFor(() => expect(mocked.find('POST', `${DRAFT}/resend`)).toHaveLength(1))
    expect(mocked.find('POST', `${DRAFT}/send`)).toHaveLength(0)
  })

  test('a failed draft names why and stays changeable', async () => {
    api(makeDraft({ state: 'failed', last_code: 'mail.recipient_refused' }))
    await renderWithRouter(editor())
    expect(
      await screen.findByText(
        'Nicht gesendet: Der Server hat einen Empfänger abgelehnt. Du kannst den Entwurf ändern und erneut senden.',
      ),
    ).toBeInTheDocument()
    expect(screen.getByLabelText('Text')).toBeEnabled()
    expect(screen.getByRole('button', { name: 'Senden …' })).toBeInTheDocument()
  })

  test('a recipient that is no address is named, and nothing is sent', async () => {
    const mocked = api(makeDraft())
    const { user } = await renderWithRouter(editor())
    const to = await screen.findByLabelText('An')
    await user.clear(to)
    await user.type(to, 'irgendwer')
    await user.click(screen.getByRole('button', { name: 'Senden …' }))
    expect(screen.getByText('„irgendwer“ ist keine Adresse.')).toBeInTheDocument()
    expect(mocked.find('PATCH', DRAFT)).toHaveLength(0)
    expect(screen.queryByRole('dialog')).toBeNull()
  })
})
