import { screen, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { SystemEntry } from '@/lib/api'
import i18n from '@/lib/i18n'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeActivity, makeConversation, makeMessage, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'
import { ticketSystemText } from '@/features/tickets/display'
import { messageAbilities } from './abilities'
import { countsAsUnread } from './conversation/timeline'

const t = i18n.t.bind(i18n)
const SYSTEM = { type: 'system', id: '00000000-0000-0000-0000-000000000000', name: 'system' }
const BODY =
  'Von `alice@example.com` am 1.12.\n\n````\n**fett** @[Mia](user:00000000-0000-7000-8000-000000000001) HC-7\n````'

function mailMessage(conversationId: string) {
  return makeMessage({ conversation_id: conversationId, kind: 'mail', author: null, body_md: BODY })
}

describe('mail taken into a ticket thread (M11 task 15a)', () => {
  test('a mail message is the mail intake, marked, its text shown as written', async () => {
    const space = makeSpace({ id: 'space-1', my_role: 'moderator' })
    const channel = makeConversation()
    const mail = mailMessage(channel.id)
    mockApi({
      ...shellRoutes(makeMe(['directory.read']), [space]),
      'GET /api/spaces/:id': space,
      'GET /api/conversations/:id': channel,
      'GET /api/conversations/:id/messages': page([mail]),
      'POST /api/conversations/:id/read': { status: 204 },
    })
    await renderApp(`/c/${channel.id}`)
    const article = await screen.findByRole('article', { name: 'Nachricht von E-Mail-Eingang' })
    expect(within(article).getByText('E-Mail')).toBeInTheDocument()
    const code = article.querySelector('pre code')
    expect(code?.textContent).toContain('**fett** @[Mia](user:')
    expect(within(article).queryByRole('strong')).toBeNull()
    expect(within(article).queryByText('Mia', { selector: 'a, button' })).toBeNull()
    expect(within(article).queryByRole('button', { name: 'Nachricht bearbeiten' })).toBeNull()
    expect(within(article).getByRole('button', { name: 'Nachricht löschen' })).toBeInTheDocument()
  })

  test('only a moderator removes a mail; nobody edits it; it counts as unread', () => {
    const mail = mailMessage('c-1')
    const post = { post: true, moderate: false } as Parameters<typeof messageAbilities>[1]
    expect(messageAbilities(mail, post, 'me')).toMatchObject({ edit: false, remove: false })
    expect(messageAbilities(mail, { ...post, moderate: true }, 'me')).toMatchObject({
      edit: false,
      remove: true,
    })
    expect(countsAsUnread(mail, 'me')).toBe(true)
    expect(countsAsUnread({ ...mail, deleted_at: '2026-12-01T00:00:00Z' }, 'me')).toBe(false)
  })

  test('a ticket the system reported names the mail intake on its timeline', async () => {
    const entry: SystemEntry = {
      key: 'ticket.created',
      actor: SYSTEM as SystemEntry['actor'],
      number: null,
      old: null,
      new: null,
    }
    expect(ticketSystemText(t, entry, 'de')).toContain('E-Mail-Eingang')
    expect(ticketSystemText(t, entry, 'de')).not.toContain('system')
    await i18n.changeLanguage('en')
    expect(ticketSystemText(t, entry, 'en')).toContain('Mail intake')
    await i18n.changeLanguage('de')
  })

  test('the activity names the mail intake and shows its snippet as it is', async () => {
    mockApi({
      ...shellRoutes(makeMe([]), []),
      'GET /api/activity': page([
        makeActivity({
          reason: 'ticket_comment',
          author: SYSTEM as NonNullable<ReturnType<typeof makeActivity>['author']>,
          snippet: 'Von alice hallo @[Mia](user:00000000-0000-7000-8000-000000000001)',
        }),
      ]),
    })
    await renderApp('/activity')
    expect(await screen.findByText('E-Mail-Eingang')).toBeInTheDocument()
    expect(
      screen.getByText('Von alice hallo @[Mia](user:00000000-0000-7000-8000-000000000001)'),
    ).toBeInTheDocument()
  })
})
