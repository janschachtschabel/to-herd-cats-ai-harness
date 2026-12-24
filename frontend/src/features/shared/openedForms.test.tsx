import { screen, waitFor } from '@testing-library/react'
import type userEvent from '@testing-library/user-event'
import { describe, expect, test } from 'vitest'
import { makeMe, mockApi, page } from '@/test/api'
import { arrives, guarded, Live } from '@/test/liveRow'
import { cases, type Row } from '@/test/openedForms'
import { renderWithRouter } from '@/test/withRouter'

// Audit 6/7, AU6-2 and AU7-6: a form saves at the version its input was made at, never
// at the live query's (a refetch in the background must not carry it over someone
// else's change unseen); after a 409 it saves at the current one, sends only what was
// changed here and names what somebody else changed meanwhile.

async function type(user: ReturnType<typeof userEvent.setup>, label: string, text: string) {
  const field = await screen.findByLabelText(label)
  await user.clear(field)
  await user.type(field, text)
}

describe('forms save what was changed here, at the version it was made at', () => {
  test.each(cases)('$name', async (given) => {
    const { row, theirs, patch, read, wrap = (r: Row) => r } = given
    const fresh = { ...row, ...theirs, version: 2 }
    const api = mockApi({
      'GET /api/admin/calendar/accounts': page([]),
      'GET /api/auth/me': makeMe(['ai.manage', 'mail.connect']),
      [`GET ${read}`]: given.paged ? page([fresh]) : wrap(fresh),
      [`PATCH ${patch}`]: guarded(2, wrap({ ...fresh, version: 3 })),
    })
    const { user } = await renderWithRouter(
      <Live first={row} form={given.form} useList={given.useList} />,
    )
    await type(user, given.label, given.typed)
    arrives(fresh)
    // What was typed stays through the refetch.
    expect(screen.getByLabelText(given.label)).toHaveValue(given.typed)
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await user.click(await screen.findByRole('button', { name: 'Aktuelle Fassung laden' }))
    const note = await screen.findByText(/^Inzwischen hat jemand anderes geändert/)
    expect(note).toHaveAttribute('role', 'status')
    expect(note).toHaveTextContent(`geändert: ${given.named}. `)
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(api.find('PATCH', patch)).toHaveLength(2))
    expect(api.find('PATCH', patch).map((call) => call.body)).toEqual([
      { ...given.mine, version: 1 },
      { ...given.mine, version: 2 },
    ])
  })
})
