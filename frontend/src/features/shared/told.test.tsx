import { act, renderHook, screen, waitFor } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { AgentLevelForm } from '@/features/agents/admin/AgentLevelForm'
import { mailKeys } from '@/features/mail/keys'
import { DraftEditor } from '@/features/mail/drafts/DraftEditor'
import { RenamePageDialog } from '@/features/wiki/RenamePageDialog'
import { ApiError } from '@/lib/api'
import { apiError, makeMe, makePage, mockApi, type Call } from '@/test/api'
import { arrives, Live, noop, versions } from '@/test/liveRow'
import { makeDraft, makeMailbox } from '@/test/mail'
import { renderWithRouter } from '@/test/withRouter'
import { useTypedVersion } from './opened'

// Audit 9, unproved notes: a conflict once told stands for the change it was told
// about. One that comes after it is a conflict of its own, never written over because
// an earlier one was seen.

const told = () => new ApiError('x.version_conflict', 409)

interface Given {
  live: { value: string; version: number }
  error: unknown
}

test('a conflict told covers the change it was told about, and no later one', () => {
  const opened = { value: 'A', version: 1 }
  const at = renderHook(({ live, error }: Given) => useTypedVersion(opened, live, error), {
    initialProps: { live: opened, error: null } as Given,
  })
  const now = (live: Given['live'], error: unknown) => {
    at.rerender({ live, error })
    return at.result.current
  }
  const first = told()
  expect(now({ value: 'A', version: 2 }, null)).toBe(2) // another field of the row
  expect(now({ value: 'B', version: 3 }, null)).toBe(1)
  expect(now({ value: 'B', version: 3 }, first)).toBe(3)
  expect(now({ value: 'C', version: 4 }, first)).toBe(3)
  expect(now({ value: 'C', version: 4 }, null)).toBe(3) // saving again resets the error
  expect(now({ value: 'C', version: 4 }, told())).toBe(4)
})

test('a conflict told before the current row is read covers the row that arrives', () => {
  const opened = { value: 'A', version: 1 }
  const error = told()
  const at = renderHook(({ live }: Given) => useTypedVersion(opened, live, error), {
    initialProps: { live: opened, error } as Given,
  })
  expect(at.result.current).toBe(1)
  at.rerender({ live: { value: 'B', version: 2 }, error })
  expect(at.result.current).toBe(2)
})

/** The server at `now.version`; anything else is a conflict. */
const server = (now: { version: number }, answer: object) => (call: Call) =>
  (call.body as { version: number }).version === now.version
    ? answer
    : apiError(409, 'x.version_conflict')

test('a page title: a second change after the conflict is a conflict again', async () => {
  const opened = makePage({ id: 'p-1', title: 'Alt', version: 1 })
  const now = { version: 2 }
  const path = '/api/pages/p-1'
  const api = mockApi({ [`PATCH ${path}`]: server(now, opened) })
  const { user } = await renderWithRouter(
    <Live first={opened} form={(p) => <RenamePageDialog open page={p} onOpenChange={noop} />} />,
  )
  const save = () => user.click(screen.getByRole('button', { name: 'Speichern' }))
  await user.type(await screen.findByLabelText('Titel'), ' neu')
  arrives({ ...opened, title: 'Ben', version: 2 })
  await save()
  await screen.findByRole('alert')
  now.version = 3
  arrives({ ...opened, title: 'Clara', version: 3 })
  await save()
  await waitFor(() => expect(api.find('PATCH', path)).toHaveLength(2))
  await screen.findByRole('alert')
  await save()
  await waitFor(() => expect(versions(api.find('PATCH', path))).toEqual([1, 2, 3]))
})

test('an agent’s level: a second change after the conflict is a conflict again', async () => {
  const now = { version: 2 }
  const path = '/api/agents/ag-1'
  const api = mockApi({ [`PATCH ${path}`]: server(now, { id: 'ag-1', level: 2, version: 4 }) })
  const { user } = await renderWithRouter(
    <Live
      first={{ level: 1, version: 1 }}
      form={(a) => (
        <AgentLevelForm
          agentId="ag-1"
          level={a.level}
          maxLevel={4}
          version={a.version}
          onReload={noop}
        />
      )}
    />,
  )
  const save = () => user.click(screen.getByRole('button', { name: 'Stufe speichern' }))
  await user.click(await screen.findByRole('radio', { name: /Stufe 2: / }))
  arrives({ level: 3, version: 2 })
  await save()
  await screen.findByRole('alert')
  now.version = 3
  arrives({ level: 4, version: 3 })
  await save()
  await waitFor(() => expect(api.find('PATCH', path)).toHaveLength(2))
  await screen.findByRole('alert')
  await save()
  await waitFor(() => expect(versions(api.find('PATCH', path))).toEqual([1, 2, 3]))
})

test('a draft: a second change after the conflict is a conflict again', async () => {
  const path = '/api/mail/drafts/draft-1'
  let stored = makeDraft({ version: 1, text: 'Alt' })
  const api = mockApi({
    'GET /api/auth/me': makeMe(['mail.connect']),
    'GET /api/mailboxes/:id/drafts': { items: [], next_cursor: null },
    [`GET ${path}`]: () => stored,
    [`PATCH ${path}`]: (call: Call) => server(stored, { ...stored, version: 9 })(call),
  })
  const { user, queryClient } = await renderWithRouter(
    <DraftEditor draftId="draft-1" mailbox={makeMailbox()} onGone={vi.fn()} />,
  )
  const save = () => user.click(screen.getByRole('button', { name: 'Speichern' }))
  const changed = async (version: number, text: string) => {
    stored = makeDraft({ version, text })
    await act(() => queryClient.refetchQueries({ queryKey: mailKeys.all }))
  }
  await user.type(await screen.findByLabelText('Text'), '!')
  await changed(2, 'Ben')
  await save()
  await screen.findByText(/Der Entwurf wurde inzwischen geändert/)
  await changed(3, 'Clara')
  await save()
  await waitFor(() => expect(api.find('PATCH', path)).toHaveLength(2))
  await screen.findByText(/Der Entwurf wurde inzwischen geändert/)
  await save()
  await waitFor(() => expect(versions(api.find('PATCH', path))).toEqual([1, 2, 3]))
})
