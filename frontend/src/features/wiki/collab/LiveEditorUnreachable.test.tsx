// Where the visual editor cannot be used, the way to the Markdown editor is named.
import { act, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, test, vi } from 'vitest'
import { makePage } from '@/test/api'
import { renderApp } from '@/test/render'
import { fake, join, liveApi, space } from './fakeLive.test-helper'

/** Every status line of the page; the page tree has an empty one of its own. */
const statuses = () => screen.getAllByRole('status').map((line) => line.textContent?.trim())

const { connections } = fake

vi.mock('./connect', async (original) => ({
  ...(await original<typeof import('./connect')>()),
  connectLive: (await import('./fakeLive.test-helper')).fakeConnectLive,
}))

// The way out is named after 8 s; the test need not wait that long.
vi.mock('./unreachableAfter', () => ({ UNREACHABLE_AFTER_MS: 400 }))

beforeEach(() => fake.reset())

describe('the live editor cannot be reached', () => {
  test('a server error on every attempt ends "Verbindet …" with the Markdown editor (U3)', async () => {
    const current = makePage({ space_id: space.id, content_md: 'alt' })
    liveApi('editor', () => current)
    await renderApp(`/spaces/${space.id}/p/handbuch?view=live`)
    await waitFor(() => expect(connections).toHaveLength(1))
    act(() => connections[0]!.handlers.onClose(1011))
    act(() => connections[0]!.handlers.onClose(1011))
    expect(statuses()).toContain('Verbindet …')
    expect(connections[0]!.destroyed).toBe(false) // the provider tries again
    act(() => connections[0]!.handlers.onClose(1011))
    expect(await screen.findByText(/immer wieder mit einem Serverfehler ab/)).toBeInTheDocument()
    expect(connections[0]!.destroyed).toBe(true)
    expect(screen.getByRole('link', { name: 'Im Markdown-Editor bearbeiten' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Neu laden' })).toBeInTheDocument()
  })

  test('live editing switched off leads to the Markdown editor', async () => {
    const current = makePage({ space_id: space.id, content_md: 'alt' })
    liveApi('editor', () => current)
    await renderApp(`/spaces/${space.id}/p/handbuch?view=live`)
    await waitFor(() => expect(connections).toHaveLength(1))
    act(() => connections[0]!.handlers.onClose(4503))
    expect(await screen.findByText(/auf diesem Server ausgeschaltet/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Im Markdown-Editor bearbeiten' })).toBeInTheDocument()
  })

  test('a connection that does not come about says so and offers Markdown, until it does', async () => {
    const current = makePage({ space_id: space.id, content_md: 'alt' })
    liveApi('editor', () => current)
    await renderApp(`/spaces/${space.id}/p/handbuch?view=live`)
    await waitFor(() => expect(connections).toHaveLength(1))
    act(() => connections[0]!.handlers.onClose(1006))
    expect(screen.queryByText(/lässt sich gerade nicht erreichen/)).toBeNull()
    expect(
      await screen.findByText(/lässt sich gerade nicht erreichen/, {}, { timeout: 5_000 }),
    ).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Im Markdown-Editor bearbeiten' })).toBeInTheDocument()
    expect(connections[0]!.destroyed).toBe(false) // it goes on trying
    join(connections[0]!)
    await waitFor(() =>
      expect(screen.queryByText(/lässt sich gerade nicht erreichen/)).not.toBeInTheDocument(),
    )
  })

  test('a server error after a sync is retried as before', async () => {
    const current = makePage({ space_id: space.id, content_md: 'alt' })
    liveApi('editor', () => current)
    await renderApp(`/spaces/${space.id}/p/handbuch?view=live`)
    await waitFor(() => expect(connections).toHaveLength(1))
    act(() => connections[0]!.handlers.onClose(1011))
    act(() => connections[0]!.handlers.onClose(1011))
    join(connections[0]!) // got in: the count starts again
    act(() => connections[0]!.handlers.onClose(1011))
    act(() => connections[0]!.handlers.onClose(1011))
    expect(connections[0]!.destroyed).toBe(false)
    expect(screen.queryByText(/immer wieder mit einem Serverfehler ab/)).not.toBeInTheDocument()
  })
})
