import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import { makeMe, mockApi, page } from '@/test/api'
import { makeDraft, makeMail } from '@/test/mail'
import { renderWithRouter } from '@/test/withRouter'
import { invalidateFor } from '@/features/messaging/live'
import type { LiveEvent } from '@/lib/live'
import { providerKeys } from '../keys'
import { MessageView } from './MessageView'

const URL_OF_MAIL = '/api/mailboxes/box-1/messages/7-1'

function api(mail = makeMail(), extra: Record<string, unknown> = {}) {
  return mockApi({
    'GET /api/auth/me': makeMe(['mail.connect']),
    'GET /api/spaces': page([]),
    'GET /api/channels': page([]),
    [`GET ${URL_OF_MAIL}`]: mail,
    ...extra,
  })
}

const view = (sends = true, onDraft = vi.fn()) => (
  <MessageView mailboxId="box-1" remoteId="7-1" sends={sends} onDraft={onDraft} onClose={vi.fn()} />
)

describe('a mail', () => {
  test('its text is text: markup in it shows as characters, never as elements or links', async () => {
    api(
      makeMail({
        text: '<script>alert(1)</script> **fett** [Bank](https://evil.test)',
      }),
    )
    const { container } = await renderWithRouter(view())
    expect(
      await screen.findByText('<script>alert(1)</script> **fett** [Bank](https://evil.test)'),
    ).toBeInTheDocument()
    expect(container.querySelector('script')).toBeNull()
    expect(container.querySelector('strong')).toBeNull()
    expect(screen.queryByRole('link', { name: 'Bank' })).toBeNull()
  })

  test('the sender always comes with the address', async () => {
    api(makeMail({ sender: { name: 'Deine Bank', address: 'x@evil.test' } }))
    await renderWithRouter(view())
    expect(await screen.findByText('Deine Bank <x@evil.test>')).toBeInTheDocument()
  })

  test('it says when the text was HTML, is cut, or the attachments are not all known', async () => {
    api(makeMail({ from_html: true, truncated: true, attachments_complete: false }))
    await renderWithRouter(view())
    expect(await screen.findByText(/Aus HTML umgewandelt/)).toBeInTheDocument()
    expect(screen.getByText('Die Mail ist gekürzt; hier steht nur ihr Anfang.')).toBeInTheDocument()
    expect(screen.getByText(/Die Anhangsliste ist unvollständig/)).toBeInTheDocument()
  })

  test('a mail too large to show says so and shows its head', async () => {
    api(makeMail({ text: '', problems: ['mail.too_large'], subject: 'Riesig' }))
    await renderWithRouter(view())
    expect(await screen.findByRole('heading', { name: 'Riesig' })).toBeInTheDocument()
    expect(
      screen.getByText('Die Mail ist zu groß, um sie hier zu zeigen; zu sehen ist nur ihr Kopf.'),
    ).toBeInTheDocument()
  })

  test('a header that does not read is said in its own words, not in a draft’s', async () => {
    api(makeMail({ problems: ['mail.header_invalid'], sender: { name: '', address: '' } }))
    await renderWithRouter(view())
    expect(await screen.findByText(/Adressen können hier fehlen/)).toBeInTheDocument()
    expect(screen.queryByText(/Betreff oder ein Name enthält Zeichen/)).toBeNull()
  })

  test('attachments are downloads with name and size', async () => {
    api(
      makeMail({
        attachments: [{ index: 0, filename: 'angebot.pdf', mime: 'application/pdf', size: 2048 }],
      }),
    )
    await renderWithRouter(view())
    const link = await screen.findByRole('link', { name: /angebot\.pdf herunterladen/ })
    expect(link).toHaveAttribute('href', `${URL_OF_MAIL}/attachments/0`)
    expect(link).toHaveAttribute('download')
  })

  test('replying makes a draft; without mail.send there is no reply', async () => {
    const mocked = api(makeMail(), { [`POST ${URL_OF_MAIL}/reply`]: makeDraft({ id: 'draft-9' }) })
    const onDraft = vi.fn()
    const { user } = await renderWithRouter(view(true, onDraft))
    await user.click(await screen.findByRole('button', { name: 'Allen antworten' }))
    await waitFor(() => expect(onDraft).toHaveBeenCalledWith('draft-9'))
    expect(mocked.find('POST', `${URL_OF_MAIL}/reply`)[0]!.body).toEqual({
      all: true,
      mail_ref_id: null,
    })
  })

  test('a reader is offered no reply', async () => {
    api()
    await renderWithRouter(view(false))
    await screen.findByRole('heading', { name: 'Angebot' })
    expect(screen.queryByRole('button', { name: 'Antworten' })).toBeNull()
    expect(screen.getByRole('button', { name: 'In Ticket übernehmen' })).toBeInTheDocument()
  })

  test('the mail server is asked once: not again on access.changed, never retried', async () => {
    const mocked = api()
    const { queryClient } = await renderWithRouter(view())
    await screen.findByRole('heading', { name: 'Angebot' })
    invalidateFor(queryClient, { type: 'access.changed' } as LiveEvent)
    invalidateFor(queryClient, { type: 'resync' } as LiveEvent)
    expect(queryClient.getQueryState(providerKeys.message('box-1', '7-1'))?.isInvalidated).toBe(
      false,
    )
    expect(mocked.find('GET', URL_OF_MAIL)).toHaveLength(1)
  })

  test('taking over into a ticket names the ticket made, or the one made before', async () => {
    const mocked = api(makeMail(), {
      'GET /api/spaces': page([
        {
          ...(await import('@/test/api')).makeSpace({
            id: 'space-1',
            name: 'Support',
            my_role: 'editor',
          }),
        },
      ]),
      [`POST ${URL_OF_MAIL}/ticket`]: {
        ref: {},
        ticket_key: 'HC-7',
        ticket_number: 7,
        conversation_id: null,
        message_id: null,
      },
    })
    const { user } = await renderWithRouter(view())
    await user.click(await screen.findByRole('button', { name: 'In Ticket übernehmen' }))
    const dialog = await screen.findByRole('dialog')
    await user.click(await within(dialog).findByRole('button', { name: 'Übernehmen' }))
    expect(await within(dialog).findByText('Übernommen als HC-7.')).toBeInTheDocument()
    expect(mocked.find('POST', `${URL_OF_MAIL}/ticket`)[0]!.body).toEqual({ space_id: 'space-1' })
  })
})
