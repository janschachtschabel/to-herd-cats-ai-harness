import { QueryClient } from '@tanstack/react-query'
import { expect, test } from 'vitest'
import { invalidateFor } from '@/features/messaging/live'
import { parseLiveEvent } from '@/lib/live'
import { mailKeys, providerKeys } from './keys'

/** Review M11 R16-5: `mail.changed` names a mailbox (ids only); it makes that mailbox's
 *  stored lists stale and never what asks a mail server. */
test('mail.changed reloads the mailbox’s stored lists, never its server', () => {
  const event = parseLiveEvent('mail.changed', '{"mailbox_id":"box-1","space_id":"s1"}')
  expect(event).toMatchObject({ type: 'mail.changed', mailboxId: 'box-1', spaceId: 's1' })
  const keys = {
    mailboxes: mailKeys.mailboxes,
    drafts: mailKeys.mailboxDrafts('box-1'),
    otherDrafts: mailKeys.mailboxDrafts('box-2'),
    refs: mailKeys.ticketRefs(7),
    apps: mailKeys.apps,
    inbox: providerKeys.inbox('box-1'),
    message: providerKeys.message('box-1', 'r1'),
  }
  const client = new QueryClient()
  for (const key of Object.values(keys)) client.setQueryData(key, { items: [] })
  invalidateFor(client, event!)
  const stale = Object.entries(keys)
    .filter(([, key]) => client.getQueryState(key)?.isInvalidated)
    .map(([name]) => name)
  expect(stale).toEqual(['mailboxes', 'drafts', 'refs'])
})
