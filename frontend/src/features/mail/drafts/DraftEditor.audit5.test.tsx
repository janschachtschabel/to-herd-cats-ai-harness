import { screen, waitFor } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { apiError, makeMe, mockApi } from '@/test/api'
import { makeDraft, makeMailbox } from '@/test/mail'
import { renderWithRouter } from '@/test/withRouter'
import { mailKeys } from '../keys'
import { DraftEditor } from './DraftEditor'

const DRAFT = '/api/mail/drafts/draft-1'

// A team mailbox's draft is several people's. After the live stream reconnects (`resync`:
// a laptop woken up) the draft is read again below the open editor, whose fields stay the
// old ones. Sending then saves them over the colleague's words, without a conflict.
test('AU5-5: a draft a colleague changed meanwhile is never overwritten without a conflict', async () => {
  let stored = makeDraft({ version: 1, text: 'Alter Text' })
  const mocked = mockApi({
    'GET /api/auth/me': makeMe(['mail.connect']),
    'GET /api/mailboxes/:id/drafts': { items: [], next_cursor: null },
    [`GET ${DRAFT}`]: () => stored,
    [`PATCH ${DRAFT}`]: () => makeDraft({ version: 3 }),
  })
  const { user, queryClient } = await renderWithRouter(
    <DraftEditor draftId="draft-1" mailbox={makeMailbox()} onGone={vi.fn()} />,
  )
  expect(await screen.findByLabelText('Text')).toHaveValue('Alter Text')

  stored = makeDraft({ version: 2, text: 'Von Ben berichtigt' })
  await queryClient.invalidateQueries({ queryKey: mailKeys.all })
  await waitFor(() => expect(mocked.find('GET', DRAFT)).toHaveLength(2))

  // Nothing typed here: the person only presses „Senden …“.
  await user.click(screen.getByRole('button', { name: 'Senden …' }))
  await screen.findByRole('dialog', { name: 'Mail senden?' })
  const overwritten = mocked
    .find('PATCH', DRAFT)
    .map((call) => call.body as { text: string; version: number })
    .filter((body) => body.version === 2 && body.text === 'Alter Text')
  expect(overwritten).toEqual([])
})

test('AU5-5: what she typed over a draft changed meanwhile is saved at the version she read', async () => {
  let stored = makeDraft({ version: 1, text: 'Alter Text' })
  const mocked = mockApi({
    'GET /api/auth/me': makeMe(['mail.connect']),
    'GET /api/mailboxes/:id/drafts': { items: [], next_cursor: null },
    [`GET ${DRAFT}`]: () => stored,
    [`PATCH ${DRAFT}`]: (call) =>
      (call.body as { version: number }).version === stored.version
        ? makeDraft({ version: 3, text: 'Alter Text!' })
        : apiError(409, 'mail.draft_version_conflict'),
  })
  const { user, queryClient } = await renderWithRouter(
    <DraftEditor draftId="draft-1" mailbox={makeMailbox()} onGone={vi.fn()} />,
  )
  await user.type(await screen.findByLabelText('Text'), '!')
  stored = makeDraft({ version: 2, text: 'Von Ben berichtigt' })
  await queryClient.invalidateQueries({ queryKey: mailKeys.all })
  await waitFor(() => expect(mocked.find('GET', DRAFT)).toHaveLength(2))
  expect(screen.getByLabelText('Text')).toHaveValue('Alter Text!')

  await user.click(screen.getByRole('button', { name: 'Senden …' }))
  expect(await screen.findByText(/Der Entwurf wurde inzwischen geändert/)).toBeInTheDocument()
  expect(screen.queryByRole('dialog')).toBeNull()
  await user.click(screen.getByRole('button', { name: 'Speichern' }))
  await waitFor(() =>
    expect(mocked.find('PATCH', DRAFT).map((c) => (c.body as { version: number }).version)).toEqual(
      [1, 2],
    ),
  )
})
