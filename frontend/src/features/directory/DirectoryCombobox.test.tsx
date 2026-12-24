import { render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { makeEntry, mockApi, page } from '@/test/api'
import { DirectoryCombobox } from './DirectoryCombobox'

// The list scrolls while the focus stays in the field (audit 5, AU5-2, the palette's gap).
test('AU5-2: the entry chosen with the arrow keys is brought into view', async () => {
  const user = userEvent.setup()
  mockApi({
    'GET /api/directory': page(
      Array.from({ length: 12 }, (_, i) => makeEntry({ id: `u${i}`, name: `Person ${i}` })),
    ),
  })
  render(
    <QueryClientProvider client={new QueryClient()}>
      <DirectoryCombobox
        control={{ id: 'who' }}
        selected={null}
        onSelect={vi.fn()}
        exclude={new Set()}
      />
    </QueryClientProvider>,
  )
  await user.click(screen.getByRole('combobox'))
  expect(await screen.findAllByRole('option')).toHaveLength(12)
  const shown = vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => undefined)
  await user.keyboard('{ArrowDown}{ArrowDown}')
  expect(shown.mock.contexts.at(-1)).toBe(screen.getAllByRole('option')[1])
})
