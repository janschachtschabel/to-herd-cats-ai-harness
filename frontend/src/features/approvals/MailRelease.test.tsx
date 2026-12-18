import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, test, vi } from 'vitest'
import type { Approval } from '@/features/approvals/queries'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeConversation, makeMessage, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { HILDA, makeApproval, makeRun } from '@/test/runs'

const DRAFT = '00000000-0000-7000-8000-0000000000d1'
const BOX = '00000000-0000-7000-8000-0000000000b1'

type Mail = NonNullable<Approval['mail']>

/** Her DM with one release card of a run that waits to send a draft. */
function dmWith(approval: Approval) {
  const me = makeMe(['directory.read', 'ai.use'], { id: 'asker' })
  const space = makeSpace({ id: 'space-1', name: 'Handbuch', my_role: 'editor' })
  const dm = makeConversation({ kind: 'dm', space_id: null, name: null })
  const message = makeMessage({
    kind: 'approval',
    author: { type: 'agent', id: HILDA.id, name: HILDA.name },
    body_md: approval.tool,
    run_id: 'run-1',
    card: { type: 'approval', id: approval.id },
    conversation_id: dm.id,
  })
  const api = mockApi({
    ...shellRoutes(me, [space]),
    'GET /api/conversations/:id': dm,
    'GET /api/conversations/:id/messages': page([message]),
    'POST /api/conversations/:id/read': { status: 204 },
    'GET /api/runs/:id': makeRun({ id: 'run-1', state: 'waiting', stop_reason: null }),
    'GET /api/approvals/:id': approval,
    'POST /api/approvals/:id/decide': approval,
  })
  return { dm, api }
}

const sending = (mail: Mail) =>
  makeApproval({
    id: 'ap-m1',
    tool: 'send_mail',
    summary: `send_mail: draft_id=${DRAFT}`,
    args: { draft_id: DRAFT },
    diff_url: null,
    mail,
  })

const SHOWN: Mail = {
  stale: false,
  mailbox_id: BOX,
  label: 'Vertrieb',
  sender: 'vertrieb@firma.example',
  to: [{ name: 'Berta Kundin', address: 'berta@kunde.example' }],
  cc: [{ name: '', address: 'chef@kunde.example' }],
  subject: 'Re: Ihre Anfrage',
  text: 'Guten Tag,\n\ndas Angebot folgt morgen.\n\nGrüße',
  reply: true,
}

describe('a release card for send_mail (plan M11 task 19)', () => {
  test('shows the person asked exactly the mail that would go out', async () => {
    const { dm } = dmWith(sending(SHOWN))
    await renderApp(`/c/${dm.id}`)
    const card = await screen.findByRole('region', { name: 'Freigabe' })
    const mail = within(card).getByRole('figure', { name: 'E-Mail, die gesendet würde' })
    expect(mail).toHaveTextContent('Vertrieb <vertrieb@firma.example>')
    expect(mail).toHaveTextContent('Berta Kundin <berta@kunde.example>')
    expect(mail).toHaveTextContent('chef@kunde.example')
    expect(mail).toHaveTextContent('Re: Ihre Anfrage')
    expect(mail).toHaveTextContent('Sie antwortet auf eine E-Mail.')
    const text = within(mail).getByLabelText('Text der E-Mail')
    expect(text.textContent).toBe(SHOWN.text)
    expect(within(card).queryByText('Angaben des Aufrufs')).toBeNull() // the mail, not its id
    expect(within(card).getByRole('button', { name: 'Freigeben' })).toBeEnabled()
  })

  test('a reply names the ticket it answers (review R19M-10)', async () => {
    const { dm } = dmWith(sending({ ...SHOWN, reply_ticket: 'HC-12' }))
    await renderApp(`/c/${dm.id}`)
    const card = await screen.findByRole('region', { name: 'Freigabe' })
    const mail = within(card).getByRole('figure', { name: 'E-Mail, die gesendet würde' })
    expect(mail).toHaveTextContent('Sie antwortet auf eine E-Mail der Aufgabe HC-12.')
  })

  test('releases at the version the card shows', async () => {
    const { dm, api } = dmWith(sending(SHOWN))
    await renderApp(`/c/${dm.id}`)
    const card = await screen.findByRole('region', { name: 'Freigabe' })
    await userEvent.click(within(card).getByRole('button', { name: 'Freigeben' }))
    await vi.waitFor(() => expect(api.find('POST', '/api/approvals/ap-m1/decide')).toHaveLength(1))
    const sent = api.find('POST', '/api/approvals/ap-m1/decide')
    expect(sent).toHaveLength(1)
    expect(sent[0]?.body).toEqual({ decision: 'approve', version: sending(SHOWN).version })
  })

  test('a stale mail shows nothing of the draft and can only be rejected', async () => {
    const stale: Mail = { stale: true, to: [], cc: [], reply: false }
    const { dm } = dmWith(sending(stale))
    await renderApp(`/c/${dm.id}`)
    const card = await screen.findByRole('region', { name: 'Freigabe' })
    expect(within(card).getByRole('note')).toHaveTextContent(/Freigeben würde nichts senden/)
    expect(within(card).queryByRole('figure')).toBeNull()
    expect(within(card).queryByRole('button', { name: 'Freigeben' })).toBeNull()
    expect(within(card).getByRole('button', { name: 'Ablehnen' })).toBeEnabled()
  })

  test('the tool is named in words', async () => {
    const { dm } = dmWith(sending(SHOWN))
    await renderApp(`/c/${dm.id}`)
    expect(
      await screen.findByRole('heading', { name: /Freigabe erbeten: E-Mail senden/ }),
    ).toBeInTheDocument()
  })
})
