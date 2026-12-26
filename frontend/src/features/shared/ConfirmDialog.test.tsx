import { act, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { describe, expect, it } from 'vitest'
import { ConfirmDialog } from './ConfirmDialog'

/** A list whose rows open a confirmation; `removeLater` takes the row away only after
 *  the dialog closed, as a list read again after a deletion does. */
function List({ removeLater = false, keep = false }: { removeLater?: boolean; keep?: boolean }) {
  const [rows, setRows] = useState(['a', 'b'])
  const [asking, setAsking] = useState<string | null>(null)
  const remove = (row: string) => setRows((now) => now.filter((r) => r !== row))
  return (
    <main>
      <h1>Liste</h1>
      <button type="button">Anderswo</button>
      {rows.map((row) => (
        <button key={row} type="button" onClick={() => setAsking(row)}>
          {`${row} löschen`}
        </button>
      ))}
      <ConfirmDialog
        open={asking !== null}
        title="Löschen?"
        text="Wirklich?"
        confirmLabel="Löschen"
        pending={false}
        error={null}
        onOpenChange={(open) => !open && setAsking(null)}
        onConfirm={() => {
          const row = asking
          setAsking(null)
          if (row && !keep) {
            if (removeLater) window.setTimeout(() => remove(row), 50)
            else remove(row)
          }
        }}
      />
    </main>
  )
}

async function confirmFor(name: string) {
  const user = userEvent.setup()
  screen.getByRole('button', { name }).focus()
  await user.keyboard('{Enter}')
  const dialog = await screen.findByRole('alertdialog')
  await user.click(screen.getByRole('button', { name: 'Löschen' }))
  await waitFor(() => expect(dialog).not.toBeInTheDocument())
  return user
}

describe('the focus once a confirmation closed (G4-2)', () => {
  it('goes back to what opened it when that is still there', async () => {
    render(<List keep />)
    await confirmFor('a löschen')
    expect(screen.getByRole('button', { name: 'a löschen' })).toHaveFocus()
  })

  it('goes to the page’s heading when the deletion took the opener away', async () => {
    render(<List />)
    await confirmFor('a löschen')
    expect(screen.queryByRole('button', { name: 'a löschen' })).toBeNull()
    expect(screen.getByRole('heading', { name: 'Liste' })).toHaveFocus()
  })

  it('follows the opener when it leaves only after the dialog closed', async () => {
    render(<List removeLater />)
    await confirmFor('a löschen')
    await waitFor(() => expect(screen.queryByRole('button', { name: 'a löschen' })).toBeNull())
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Liste' })).toHaveFocus())
  })

  it('leaves a focus the person moved meanwhile where it is', async () => {
    render(<List removeLater />)
    await confirmFor('a löschen')
    act(() => screen.getByRole('button', { name: 'Anderswo' }).focus())
    await waitFor(() => expect(screen.queryByRole('button', { name: 'a löschen' })).toBeNull())
    expect(screen.getByRole('button', { name: 'Anderswo' })).toHaveFocus()
  })
})
