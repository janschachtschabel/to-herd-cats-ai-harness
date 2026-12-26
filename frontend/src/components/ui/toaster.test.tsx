import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { clearNotices, currentNotices, notify } from '@/lib/notify'
import { noteSignedIn } from '@/lib/signedIn'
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
})
