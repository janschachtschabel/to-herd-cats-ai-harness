import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Pencil } from 'lucide-react'
import { describe, expect, it } from 'vitest'
import { Button } from './button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from './dropdown-menu'

const hints = () => [...document.querySelectorAll('[data-slot="hint"]')].map((h) => h.textContent)

describe('a button that is only an icon', () => {
  it('shows its name on keyboard focus, without being described by it', async () => {
    const user = userEvent.setup()
    render(
      <Button size="icon-sm" aria-label="Titel ändern">
        <Pencil aria-hidden />
      </Button>,
    )
    expect(hints()).toEqual([])
    await user.tab()
    const button = screen.getByRole('button', { name: 'Titel ändern' })
    expect(button).toHaveFocus()
    expect(hints()[0]).toContain('Titel ändern')
    expect(button).not.toHaveAttribute('aria-describedby')
  })

  it('keeps a description of its own', () => {
    render(<Button size="icon" aria-label="Senden" aria-describedby="why" />)
    expect(screen.getByRole('button')).toHaveAttribute('aria-describedby', 'why')
  })

  it('still opens its menu from the keyboard and says that it is open', async () => {
    const user = userEvent.setup()
    render(
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button size="icon" aria-label="Weitere Aktionen" />
        </DropdownMenuTrigger>
        <DropdownMenuContent>
          <DropdownMenuItem>Umbenennen</DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>,
    )
    const trigger = screen.getByRole('button')
    expect(trigger).toHaveAttribute('data-state', 'closed')
    await user.tab()
    await user.keyboard('{Enter}')
    expect(await screen.findByRole('menuitem', { name: 'Umbenennen' })).toBeVisible()
    expect(trigger).toHaveAttribute('aria-expanded', 'true')
    await user.keyboard('{Escape}')
    expect(trigger).toHaveFocus()
  })
})

it('a button with words has no hint', async () => {
  const user = userEvent.setup()
  render(<Button title="mehr">Speichern</Button>)
  await user.tab()
  expect(hints()).toEqual([])
  expect(screen.getByRole('button')).toHaveAttribute('title', 'mehr')
})
