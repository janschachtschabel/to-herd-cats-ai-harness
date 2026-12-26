import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { TFunction } from 'i18next'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { clearNotices, currentNotices, notify } from '@/lib/notify'
import { noteSignedIn } from '@/lib/signedIn'
import { notifyWithUndo } from '@/lib/undo'
import { Toaster } from './toaster'

const say = (notice: Parameters<typeof notify>[0]) => act(() => notify(notice))
const shown = () => currentNotices().map((n) => n.text)

beforeEach(() => act(clearNotices))

describe('notices', () => {
  it('shows what was done and lets one close it', async () => {
    const user = userEvent.setup()
    render(<Toaster />)
    expect(screen.queryByRole('region')).toBeNull()
    say({ text: 'Gespeichert' })
    expect(screen.getAllByText('Gespeichert')[0]).toBeVisible()
    await user.click(screen.getByRole('button', { name: 'Meldung schließen' }))
    expect(shown()).toEqual([])
  })

  it('says the same thing once and keeps three at most', () => {
    render(<Toaster />)
    say({ id: 'copy', text: 'Kopiert' })
    say({ id: 'copy', text: 'Wieder kopiert' })
    expect(shown()).toEqual(['Wieder kopiert'])
    for (const text of ['a', 'b', 'c']) say({ text })
    expect(shown()).toEqual(['a', 'b', 'c'])
  })

  it('runs its action once and goes', async () => {
    const user = userEvent.setup()
    const run = vi.fn()
    render(<Toaster />)
    say({ text: 'Im Papierkorb', action: { label: 'Rückgängig', run } })
    await user.click(screen.getByRole('button', { name: 'Rückgängig' }))
    expect(run).toHaveBeenCalledOnce()
    expect(shown()).toEqual([])
  })

  it('goes by itself; a refused undo stays', () => {
    vi.useFakeTimers()
    try {
      render(<Toaster />)
      say({ text: 'Fertig' })
      say({ text: 'Ging nicht', tone: 'error' })
      act(() => void vi.advanceTimersByTime(20_000))
      expect(shown()).toEqual(['Ging nicht'])
    } finally {
      vi.useRealTimers()
    }
  })

  it('never shows one person what another did', () => {
    act(() => noteSignedIn('one'))
    say({ text: 'Seite „Gehalt“ gelöscht' })
    act(() => noteSignedIn('two'))
    expect(shown()).toEqual([])
    act(() => noteSignedIn(null))
  })

  it('goes with the person who signs out, also what an undo has yet to say', async () => {
    act(() => noteSignedIn('one'))
    let finish = () => {}
    const undo = () => new Promise<void>((resolve) => (finish = resolve))
    render(<Toaster />)
    act(() =>
      notifyWithUndo(((key: string) => key) as unknown as TFunction, {
        id: 'x',
        text: 'Seite „Gehalt“ gelöscht',
        undone: 'Wieder da',
        undo,
      }),
    )
    await userEvent.setup().click(screen.getByRole('button', { name: 'notices.undo' }))
    say({ text: 'Gespeichert' })
    act(() => noteSignedIn(null))
    expect(shown()).toEqual([])
    await act(async () => finish())
    expect(shown()).toEqual([])
  })

  it('gives the focus back once the last one is closed from the keyboard', async () => {
    const user = userEvent.setup()
    render(
      <>
        <button>Vorher</button>
        <Toaster />
      </>,
    )
    say({ text: 'Gespeichert' })
    const before = screen.getByRole('button', { name: 'Vorher' })
    before.focus()
    act(() => screen.getByRole('button', { name: 'Meldung schließen' }).focus())
    await user.keyboard('{Enter}')
    expect(shown()).toEqual([])
    expect(before).toHaveFocus()
  })
})
