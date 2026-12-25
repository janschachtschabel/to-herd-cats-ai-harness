import { fireEvent, screen, waitFor } from '@testing-library/react'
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

test('a formula that defines something or nests without end shows its source', async () => {
  const deep = `${'x^{'.repeat(200)}x${'}'.repeat(200)}`
  await show(`$\`\\def\\a{xx}\\a\`$\n\n$\`${deep}\`$\n\n$\`y\`$\n`)
  const body = await page()
  await waitFor(() => expect(body.querySelectorAll('math')).toHaveLength(1))
  expect(body.querySelector('.katex-error')).toHaveTextContent('\\def\\a{xx}\\a')
  expect(body.querySelectorAll('.formula')[1]!.innerHTML).toBe(deep)
})

test('beyond what a page may cost, formulas stay their source', async () => {
  const long = `x${'+x'.repeat(2_400)}`
  await show(`${`\`\`\`math\n${long}\n\`\`\`\n\n`.repeat(13)}Ende $\`y\`$ hier\n`)
  const body = await page()
  expect(body.querySelectorAll('.formula')).toHaveLength(12)
  expect(body.querySelectorAll('pre')).toHaveLength(1)
  expect(body).toHaveTextContent('Ende $y$ hier')
})

test('a formula copied alone goes with its source, as Markdown and for the visual editor', async () => {
  await show('Mit $`a < b`$ und\n\n```math\n\\frac{a}{b}\n```\n')
  const [inline, block] = (await page()).querySelectorAll('.formula')
  const copied = (from: Node, to: Node) => {
    getSelection()!.setBaseAndExtent(from, 0, to, to.childNodes.length)
    const data: Record<string, string> = {}
    const clipboardData = { setData: (type: string, value: string) => (data[type] = value) }
    const kept = fireEvent.copy(inline!.contains(to) ? inline! : block!, { clipboardData })
    return kept ? 'as the browser does' : data
  }
  expect(copied(inline!.firstChild!, inline!.firstChild!)).toEqual({
    'text/plain': '$`a < b`$',
    'text/html': '<span data-latex="a &lt; b" class="formula"></span>',
  })
  expect(copied(block!.firstChild!, block!.firstChild!)).toEqual({
    'text/plain': '```math\n\\frac{a}{b}\n```',
    'text/html': '<span data-latex="\\frac{a}{b}" class="formula formula-block"></span>',
  })
  expect(copied(inline!, block!)).toBe('as the browser does')
})
