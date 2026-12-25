// Review of 1.3.0, E-5: writing beside a preview full of formulas never turns them into
// their source, and draws only those that changed.
import { render, waitFor } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { MarkdownContent } from '../MarkdownContent'
import katex from './katex'

const spent = vi.hoisted(() => ({ each: 0 }))
vi.mock('./katex', async (original) => {
  const { default: real } = await original<typeof import('./katex')>()
  const draw = vi.fn((...args: Parameters<typeof real.__renderToDomTree>) => {
    const until = performance.now() + spent.each
    while (performance.now() < until);
    return real.__renderToDomTree(...args)
  })
  return { default: Object.assign(Object.create(real), { __renderToDomTree: draw }) }
})
const drawings = vi.mocked(katex.__renderToDomTree)

const formulas = (name: string) =>
  Array.from({ length: 12 }, (_, i) => `Zeile $\`${name}_{${i}}\`$`).join('\n\n')
const content = (markdown: string) => <MarkdownContent spaceId="s" markdown={markdown} />

test('typing leaves the drawn formulas alone; changed ones stand until the new are drawn', async () => {
  const { container, rerender, unmount } = render(content(formulas('a')))
  const drawn = () => container.querySelectorAll('.formula .katex').length
  await waitFor(() => expect(drawn()).toBe(12))
  spent.each = 20 // three of them are a turn's work
  drawings.mockClear()
  for (const text of ['x', 'xy', 'xyz']) {
    rerender(content(`${formulas('a')}\n\n${text}`))
    expect(drawn()).toBe(12)
  }
  expect(drawings).not.toHaveBeenCalled()

  rerender(content(formulas('b')))
  expect(drawn()).toBe(12)
  rerender(content(formulas('c')))
  expect(drawn()).toBe(12)
  const shown = () => [...container.querySelectorAll('annotation')].map((e) => e.textContent)
  await waitFor(() => expect(shown()).toEqual(Array.from({ length: 12 }, (_, i) => `c_{${i}}`)))
  expect(drawings.mock.calls.filter(([latex]) => latex.startsWith('b')).length).toBeLessThan(6)

  // What left the page is not drawn any more.
  rerender(content(formulas('d')))
  unmount()
  drawings.mockClear()
  await new Promise((resolve) => setTimeout(resolve, 100))
  expect(drawings).not.toHaveBeenCalled()
})
