import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { CopyButton } from './CopyButton'

// Without https (and not on localhost) a browser has no `navigator.clipboard`; with it,
// it may refuse (audit 5, AU5-10): nobody is told "copied" then.
afterEach(() => vi.unstubAllGlobals())

const clipboards: [string, Clipboard | undefined][] = [
  ['is missing', undefined],
  [
    'refuses',
    { writeText: () => Promise.reject(new DOMException('no', 'NotAllowedError')) } as never,
  ],
]

test.each(clipboards)('AU5-10: says so when the clipboard %s', async (_name, clipboard) => {
  const user = userEvent.setup()
  Object.defineProperty(navigator, 'clipboard', { value: clipboard, configurable: true })
  render(<CopyButton text="geheim" label="Token kopieren" />)
  await user.click(screen.getByRole('button', { name: 'Token kopieren' }))
  expect(await screen.findByText(/Kopieren ging nicht/)).toBeInTheDocument()
  expect(screen.queryByText('Kopiert')).toBeNull()
})
