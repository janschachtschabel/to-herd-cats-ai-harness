import { screen, waitFor } from '@testing-library/react'
import { expect, test } from 'vitest'
import { renderWithRouter } from '@/test/withRouter'
import { MarkdownContent } from '../MarkdownContent'

const show = (markdown: string) =>
  renderWithRouter(
    <div data-testid="page">
      <MarkdownContent spaceId="s" markdown={markdown} />
    </div>,
  )
const page = () => screen.findByTestId('page')

test('a formula in the text and one on its own line are drawn, readable aloud', async () => {
  await show('Es gilt $`x^2`$ immer.\n\n```math\n\\frac{a}{b}\n```\n')
  const body = await page()
  await waitFor(() => expect(body.querySelectorAll('math')).toHaveLength(2))
  expect(body.querySelector('p .katex-html')).toHaveAttribute('aria-hidden', 'true')
  expect(body.querySelectorAll('.formula-block .katex-display')).toHaveLength(1)
  expect(body.querySelector('pre, code')).toBeNull()
  // The two `$` belong to the formula, the words around it stay.
  expect(body.querySelector('p')!.childNodes[0]).toHaveTextContent('Es gilt')
  expect(body.querySelector('p')!.lastChild).toHaveTextContent('immer.')
  expect(body.querySelector('p')!.lastChild!.textContent).not.toContain('$')
})

test('amounts of money and other code stay what they are', async () => {
  await show('5 $ und 10 $, $$20$$, `x` und $ `y` $\n\n```js\nx\n```\n')
  const body = await page()
  expect(body).toHaveTextContent('5 $ und 10 $, $$20$$, x und $ y $')
  expect(body.querySelector('.formula')).toBeNull()
  expect(body.querySelectorAll('code')).toHaveLength(3)
})

test('a formula opens no address, and one that makes no sense shows its source', async () => {
  await show('$`\\href{javascript:alert(1)}{x}`$\n\n$`\\frac{a`$\n')
  const body = await page()
  await waitFor(() => expect(body.querySelector('.katex-error')).toHaveTextContent('\\frac{a'))
  expect(body.querySelector('a')).toBeNull()
})
