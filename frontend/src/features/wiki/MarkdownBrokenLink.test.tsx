import {
  createMemoryHistory,
  createRootRoute,
  createRouter,
  RouterProvider,
} from '@tanstack/react-router'
import { render, screen } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { MarkdownContent } from './MarkdownContent'

// Review G4-3: a link whose address starts with `wiki:` (or `wiki-missing:`), as any
// editor can type it, is decoded with `decodeURIComponent` while rendering. A percent
// escape that is no UTF-8 (`%FF`) throws there, so the whole page (and every preview
// of it: the editor's, a version, a skill, a proposal) no longer renders at all.
function renderMarkdown(markdown: string) {
  const router = createRouter({
    routeTree: createRootRoute({
      component: () => <MarkdownContent spaceId="s1" markdown={markdown} lookup={new Map()} />,
    }),
    history: createMemoryHistory({ initialEntries: ['/'] }),
  })
  return render(<RouterProvider router={router} />)
}

describe('a page with a malformed wiki address (G4-3)', () => {
  test.each(['wiki:%FF', 'wiki-missing:%E0%A4'])('still renders its text (%s)', async (href) => {
    renderMarkdown(`Vor dem Link.\n\n[kaputt](${href})\n\nNach dem Link.`)
    expect(await screen.findByText('Vor dem Link.')).toBeInTheDocument()
    expect(screen.getByText('Nach dem Link.')).toBeInTheDocument()
    expect(screen.getByText('kaputt')).toBeInTheDocument()
  })
})
