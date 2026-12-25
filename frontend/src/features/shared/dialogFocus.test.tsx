import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { describe, expect, test } from 'vitest'
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'

/** A page with a dialog opened from state, by a button or from a menu. */
function Page({ field = false, onClose }: { field?: boolean; onClose?: () => void }) {
  const [open, setOpen] = useState(false)
  const [gone, setGone] = useState(false)
  return (
    <main>
      <h1>Seite</h1>
      <input aria-label="Suche" />
      {!gone && <button onClick={() => setOpen(true)}>Neu</button>}
      <DropdownMenu>
        <DropdownMenuTrigger>Mehr</DropdownMenuTrigger>
        <DropdownMenuContent>
          <DropdownMenuItem onSelect={() => setOpen(true)}>Umbenennen</DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
      <Dialog
        open={open}
        onOpenChange={(next) => {
          setOpen(next)
          onClose?.()
        }}
      >
        <DialogContent>
          <DialogTitle>Anlegen</DialogTitle>
          <DialogDescription>Etwas Neues</DialogDescription>
          {field && <input aria-label="Name" autoFocus />}
          <button onClick={() => setGone(true)}>Knopf entfernen</button>
        </DialogContent>
      </Dialog>
    </main>
  )
}

describe('a dialog opened from state gives the focus back (D-9)', () => {
  test.each([false, true])('to its button, a focused field in it or not (%s)', async (field) => {
    const user = userEvent.setup()
    render(<Page field={field} />)
    await user.click(screen.getByRole('button', { name: 'Neu' }))
    await screen.findByRole('dialog')
    await user.keyboard('{Escape}')
    await waitFor(() => expect(screen.getByRole('button', { name: 'Neu' })).toHaveFocus())
  })

  test('to the button of the menu it was chosen from', async () => {
    const user = userEvent.setup()
    render(<Page />)
    screen.getByRole('button', { name: 'Mehr' }).focus()
    await user.keyboard('{Enter}')
    await screen.findByRole('menu')
    await user.keyboard('{Enter}')
    await screen.findByRole('dialog')
    await user.keyboard('{Escape}')
    await waitFor(() => expect(screen.getByRole('button', { name: 'Mehr' })).toHaveFocus())
  })

  test('to the heading where its button is gone', async () => {
    const user = userEvent.setup()
    render(<Page />)
    await user.click(screen.getByRole('button', { name: 'Neu' }))
    await user.click(await screen.findByRole('button', { name: 'Knopf entfernen' }))
    await user.keyboard('{Escape}')
    await waitFor(() => expect(screen.getByRole('heading', { name: 'Seite' })).toHaveFocus())
  })

  test('but leaves it where it was put on purpose', async () => {
    const user = userEvent.setup()
    const search = () => screen.getByLabelText('Suche')
    render(<Page onClose={() => setTimeout(() => search().focus())} />)
    await user.click(screen.getByRole('button', { name: 'Neu' }))
    await screen.findByRole('dialog')
    await user.keyboard('{Escape}')
    await waitFor(() => expect(search()).toHaveFocus())
    await new Promise((resolve) => setTimeout(resolve, 20))
    expect(search()).toHaveFocus()
  })
})
