import { screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import type { Message } from '@/lib/api'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { makeConversation, makeMessage, shellRoutes, uid } from '@/test/messaging'
import { renderApp } from '@/test/render'

const me = makeMe(['directory.read'])

/** jsdom lays nothing out: a list 400 px high with 2,000 px in it begins at 300 px,
 *  the mark at 900 px. */
function laidOut() {
  vi.spyOn(Element.prototype, 'scrollHeight', 'get').mockReturnValue(2000)
  vi.spyOn(Element.prototype, 'clientHeight', 'get').mockReturnValue(400)
  vi.spyOn(Element.prototype, 'getBoundingClientRect').mockImplementation(function (this: Element) {
    return { top: this.hasAttribute('data-new-marker') ? 900 : 300 } as DOMRect
  })
  return vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => undefined)
}

function open(id: string, messages: Message[]) {
  const space = makeSpace({ id: 'space-1', name: 'Handbuch' })
  mockApi({
    ...shellRoutes(me, [space]),
    'GET /api/spaces/:id': space,
    'GET /api/conversations/:id': makeConversation({ id }),
    'GET /api/conversations/:id/messages': page(messages),
    'GET /api/conversations/:id/read': {
      last_read_message_id: messages.at(-1)!.id,
      last_read_message_at: messages.at(-1)!.created_at,
    },
    'POST /api/conversations/:id/read': { status: 204 },
  })
}

test('the mark "new" is scrolled to within the list, the page around it stays', async () => {
  const intoView = laidOut()
  const id = uid()
  const at = (hour: string) =>
    makeMessage({ conversation_id: id, created_at: `2026-11-13T${hour}:00:00Z` })
  const read = at('08')
  open(id, [at('09'), read])
  await renderApp(`/c/${id}`)
  await screen.findByText('Neu')
  expect(screen.getByRole('region', { name: 'Nachrichtenverlauf' }).scrollTop).toBe(600)
  expect(intoView).not.toHaveBeenCalled()
})

test('a message somebody asked for is brought into sight', async () => {
  const intoView = laidOut()
  const id = uid()
  const asked = makeMessage({ conversation_id: id, body_md: 'Gesucht' })
  open(id, [asked])
  await renderApp(`/c/${id}?message=${asked.id}`)
  await screen.findByText('Gesucht')
  expect(intoView).toHaveBeenCalledWith({ block: 'center' })
})
