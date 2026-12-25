import { act, fireEvent, screen, waitFor } from '@testing-library/react'
import { beforeEach, expect, test, vi } from 'vitest'
import { yXmlFragmentToProseMirrorRootNode } from '@tiptap/y-tiptap'
import { getSchema } from '@tiptap/core'
import { extensions } from '@collab/schema.mjs'
import { apiError, makeAttachment, makePage } from '@/test/api'
import { renderApp } from '@/test/render'
import { fake, join, liveApi, space, typeInto } from './fakeLive.test-helper'
import { sendable } from './insert/tools.test-helper'

vi.mock('./connect', async (original) => ({
  ...(await original<typeof import('./connect')>()),
  connectLive: (await import('./fakeLive.test-helper')).fakeConnectLive,
}))

beforeEach(() => fake.reset())

const ATTACHMENTS = 'POST /api/pages/:id/attachments'
const uploaded = () => ({
  status: 201,
  body: makeAttachment({ id: 'a1', filename: 'foto.png', mime: 'image/png' }),
})

/** The live editor with a picture pasted whose upload answers once `answer` is called. */
async function pasted(reply: () => { status: number; body: unknown } | Response) {
  let answer = () => {}
  const held = new Promise<void>((resolve) => (answer = resolve))
  const current = makePage({ space_id: space.id, content_md: 'Alter Text' })
  liveApi('editor', () => current, {
    [ATTACHMENTS]: async () => {
      await held
      return reply()
    },
  })
  const { router, user } = await renderApp(`/spaces/${space.id}/p/handbuch?view=live`)
  await waitFor(() => expect(fake.connections).toHaveLength(1))
  const connection = fake.connections[0]!
  join(connection)
  typeInto(connection.doc, 'eins')
  const files = [await sendable('foto.png', 'image/png')]
  const text = await screen.findByRole('textbox', { name: /Inhalt von/ })
  act(() => void fireEvent.paste(text, { clipboardData: { files, getData: () => '' } }))
  await screen.findByText(/foto\.png/)
  const images = () => {
    const fragment = connection.doc.getXmlFragment('default')
    const root = yXmlFragmentToProseMirrorRootNode(fragment, getSchema(extensions()))
    return JSON.stringify(root.toJSON()).match(/"type":"image"/g)?.length ?? 0
  }
  return { router, user, images, answer: () => act(async () => answer()) }
}

const later = () => act(() => new Promise((resolve) => setTimeout(resolve, 60)))

test('"Fertig" waits for a pasted picture: it stands in the text that is saved', async () => {
  const { router, user, images, answer } = await pasted(uploaded)
  await user.click(screen.getByRole('button', { name: 'Fertig' }))
  await later()
  expect(router.state.location.search).toEqual({ view: 'live' })
  expect(fake.events).not.toContain('flushed')
  await answer()
  await waitFor(() => expect(router.state.location.search).toEqual({}))
  expect(images()).toBe(1)
})

test('"Fertig" stays where a pasted picture was refused, and says so', async () => {
  const { router, user, answer } = await pasted(
    () => apiError(413, 'attachment.too_large') as never,
  )
  await user.click(screen.getByRole('button', { name: 'Fertig' }))
  await answer()
  await waitFor(() => expect(screen.getByRole('button', { name: 'Fertig' })).toBeEnabled())
  expect(router.state.location.search).toEqual({ view: 'live' })
  expect(await screen.findByRole('alert')).toBeInTheDocument()
  // Told once: the next "Fertig" leaves.
  await user.click(screen.getByRole('button', { name: 'Fertig' }))
  await waitFor(() => expect(router.state.location.search).toEqual({}))
})

test('leaving while a picture uploads waits for it, and asks where it was refused', async () => {
  const { router, answer } = await pasted(() => apiError(413, 'attachment.too_large') as never)
  const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
  act(() => void router.navigate({ to: '/spaces/$spaceId', params: { spaceId: space.id } }))
  await later()
  expect(confirm).not.toHaveBeenCalled()
  await answer()
  await waitFor(() => expect(confirm).toHaveBeenCalledTimes(1))
  expect(confirm.mock.calls[0]![0]).toMatch(/noch nicht im Text/)
  expect(router.state.location.search).toEqual({ view: 'live' })
})
