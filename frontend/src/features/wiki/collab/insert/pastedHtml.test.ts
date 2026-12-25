import { afterEach, expect, test } from 'vitest'
import type { Editor } from '@tiptap/core'
import { boundEditor, markdownOf, paragraph } from './testEditor.test-helper'
import { pastedHtml } from './pastedHtml'

let editor: Editor | null = null
afterEach(() => editor?.destroy())

/** What the page holds once the HTML was pasted into it. */
async function pasted(html: string) {
  editor = await boundEditor(paragraph())
  editor.view.pasteHTML(pastedHtml(html), new Event('paste') as ClipboardEvent)
  return markdownOf(editor).trim()
}

const drawn = '<span class="katex"><span class="katex-mathml">E</span><i>E=mc</i></span>'

test('a formula copied from a page is the formula again, in the text and on its own line', async () => {
  const html =
    `<p>Es gilt <span class="formula" data-latex="E = mc^2">${drawn}</span> immer.</p>` +
    `<span class="formula formula-block" data-latex="\\frac{a}{b}\n &lt; c">${drawn}</span><p>Ende</p>`
  expect(await pasted(html)).toBe(
    'Es gilt $`E = mc^2`$ immer.\n\n```math\n\\frac{a}{b}\n < c\n```\n\nEnde',
  )
})

test('so is one of another site that carries its LaTeX', async () => {
  const katex = (latex: string) =>
    `<span class="katex"><span class="katex-mathml"><math><semantics><mi>x</mi>` +
    `<annotation encoding="application/x-tex">${latex}</annotation></semantics></math></span>` +
    `<span class="katex-html">x</span></span>`
  const html = `<p>Mit ${katex('x\n+ 1')} und</p><span class="katex-display">${katex('y')}</span>`
  expect(await pasted(html)).toBe('Mit $`x + 1`$ und\n\n```math\ny\n```')
  expect(
    await pasted('<p>a <math><annotation encoding="application/x-tex">z</annotation></math></p>'),
  ).toBe('a $`z`$')
})

test('one from Wikipedia comes once, whether its hidden MathML was copied or its picture', async () => {
  const latex = '{\\displaystyle E=mc^{2}}'
  const math = `<span style="display: none"><math><semantics><mi>E</mi><annotation encoding="application/x-tex">${latex}</annotation></semantics></math></span>`
  const picture = (kind: string) =>
    `<img src="https://wikimedia.org/svg/9f7" class="mwe-math-fallback-image-${kind}" alt="${latex}">`
  const inline = `<span class="mwe-math-element">${math}${picture('inline')}</span>`
  expect(await pasted(`<p>Es gilt ${inline} immer.</p>`)).toBe(`Es gilt $\`${latex}\`$ immer.`)
  expect(await pasted(`<p>Es gilt ${picture('inline')} immer.</p>`)).toBe(
    `Es gilt $\`${latex}\`$ immer.`,
  )
  const block = `<div class="mwe-math-element">${math.replace('<math', '<math display="block"')}${picture('display')}</div>`
  expect(await pasted(`<p>a</p>${block}<p>b</p>`)).toBe(`a\n\n\`\`\`math\n${latex}\n\`\`\`\n\nb`)
})

test('addresses of this site are written without it, others stay', async () => {
  const here = window.location.origin
  const html =
    `<p><a href="${here}/spaces/1/p/plan?x=1#ziel">Plan</a> <a href="https://example.com/a">B</a> ` +
    `<a href="${here}.example.com/a">C</a></p><p><img src="${here}/api/attachments/7?inline=1" alt="Zelt"></p>`
  const markdown = await pasted(html)
  expect(markdown).toContain('[Plan](/spaces/1/p/plan?x=1#ziel)')
  expect(markdown).toContain('[B](https://example.com/a)')
  expect(markdown).toContain(`[C](${here}.example.com/a)`)
  expect(markdown).toContain('![Zelt](/api/attachments/7?inline=1)')
})

test('a page’s image keeps the spaces the browser drops around it', async () => {
  const image = '<img src="/api/attachments/7" alt="Zelt">'
  expect(await pasted(`<p>Bild${image}da (${image}) und <b>fett</b>${image}.</p>`)).toBe(
    'Bild ![Zelt](/api/attachments/7) da (![Zelt](/api/attachments/7)) und **fett** ![Zelt](/api/attachments/7).',
  )
})

test('what the editor itself copied, and what needs nothing, stays as it is', () => {
  const own = `<p data-pm-slice="1 1 []">a<img src="${window.location.origin}/x">b</p>`
  expect(pastedHtml(own)).toBe(own)
  expect(pastedHtml('<td>A &amp; B')).toBe('<td>A &amp; B')
  // Nothing to make a formula of.
  expect(pastedHtml('<span class="formula" data-latex=" ">x</span>')).toContain('>x</span>')
})
