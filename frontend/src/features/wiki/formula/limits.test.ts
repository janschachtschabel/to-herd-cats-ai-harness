import { expect, test } from 'vitest'
import katex from './katex'
import { fits, MAX_LENGTH, pageBudget, settings } from './limits'

const drawing = (latex: string) => katex.__renderToDomTree(latex, settings(katex, true))
const html = (latex: string, block = true) => katex.renderToString(latex, settings(katex, block))
const filled = (unit: string) => unit.repeat(Math.floor(MAX_LENGTH / unit.length))
const nested = (open: string, close: string, times: number) =>
  `${open.repeat(times)}x${close.repeat(times)}`

const ORDINARY = [
  'x_{1,2} = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}',
  '\\int_0^\\infty e^{-x^2}\\,dx = \\frac{\\sqrt{\\pi}}{2}',
  '\\lim_{n \\to \\infty} \\left(1 + \\frac{1}{n}\\right)^n = e \\ne \\pi',
  'f(x) = \\begin{cases} x^2 & \\text{für } x \\ge 0 \\\\ -x & \\text{sonst} \\end{cases}',
  'A = \\begin{pmatrix} a_{11} & \\cdots & a_{1n} \\\\ \\vdots & \\ddots & \\vdots \\\\ a_{m1} & \\cdots & a_{mn} \\end{pmatrix}',
  '\\begin{aligned} (a+b)^2 &= a^2 + 2ab + b^2 \\\\ &\\ge 4ab \\end{aligned}',
  '\\begin{align} a &= b \\tag{1} \\\\ c &= d \\nonumber \\\\ e &= f \\tag*{$x^2$} \\\\ g &= h \\end{align}',
  '\\begin{gather} \\oint_{\\partial S} \\vec E \\cdot d\\vec A = \\frac{Q}{\\varepsilon_0} \\notag \\\\ x \\end{gather}',
  '\\begin{array}{c|cc} & 0 & 1 \\\\ \\hline 0 & 0 & 1 \\end{array} \\qquad \\underbrace{1+\\dots+n}_{n(n+1)/2}',
  '\\Set{ x \\in \\R | x^2 < 2 } \\quad \\Braket{\\phi | \\psi} \\quad p \\implies q \\pmod 7',
  '\\cfrac{1}{1+\\cfrac{1}{1+\\cfrac{1}{1+\\cfrac{1}{1+\\cfrac{1}{1+\\cfrac{1}{1+\\cfrac{1}{x}}}}}}}',
  'x \\tag{A.\\textbf{2}}',
]

test('ordinary formulas look as KaTeX alone draws them', () => {
  for (const latex of ORDINARY) {
    expect(fits(drawing(latex)), latex).toBe(true)
    expect(html(latex)).toBe(katex.renderToString(latex, { displayMode: true, strict: 'ignore' }))
  }
})

test('large ones do too: a 12×12 matrix, a calculation over 60 lines', () => {
  const row = Array(12).fill('\\frac{a_{ij}}{2}').join(' & ')
  const matrix = `\\begin{pmatrix}${Array(12).fill(row).join('\\\\')}\\end{pmatrix}`
  const line = 'x_{n+1} &= \\frac{1}{2}\\left(x_n + \\frac{a}{x_n}\\right)\\,dx \\ne 0'
  for (const latex of [
    matrix,
    `\\begin{aligned}${Array(60).fill(line).join('\\\\')}\\end{aligned}`,
  ]) {
    expect(fits(drawing(latex))).toBe(true)
  }
})

test.each([
  '\\def\\a{xx}\\a',
  '\\def \\a{xx}\\a',
  '{\\bf\\def\\a{xx}\\a}',
  'x\\\\\\def\\a{xx}\\a',
  '\\verb\\a\\\\def\\a{xx}\\a',
  '%\\\\\n\\def\\a{xx}\\a',
  '\\text{\\def\\a{xx}\\a}',
  '\\expandafter\\def\\noexpand\\a{xx}\\a',
  '\\gdef\\a{xx}\\a',
  '\\edef\\a{xx}\\a',
  '\\xdef\\a{xx}\\a',
  '\\global\\def\\a{xx}\\a',
  '\\long\\def\\a{xx}\\a',
  '\\global\\let\\a=x\\a',
  '\\let\\a=x\\a',
  '\\futurelet\\a xx\\a',
  '\\newcommand{\\a}{xx}\\a',
  '\\newcommand\\a{xx}\\a',
  '\\renewcommand{\\frac}{xx}\\frac',
  '\\providecommand{\\a}{xx}\\a',
  '\\gdef\\df@tag{xx}\\df@tag',
  '\\message{x}',
  '\\errmessage{x}',
  '\\show\\frac',
])('a definition is refused: %s', (latex) => {
  expect(() => html(latex)).toThrow(/is not allowed here/)
})

test('no way around the refusal: a character by its number, a tag named twice', () => {
  expect(() => html('\\char92 def\\a')).toThrow(/Undefined control sequence: .a/)
  expect(html('a \\\\def')).toContain('def') // a line break before a word defines nothing
  expect(() => html('x\\tag{qq}\\tag{qq}')).toThrow(/Multiple/)
  const tag = (latex: string) => html(latex).match(/<mtext>qq<\/mtext>/g)?.length ?? 0
  expect(tag('x\\tag*{qq}')).toBe(1)
  expect(tag(`x\\tag*{qq}${'\\df@tag'.repeat(9)}`)).toBeLessThan(2)
})

/** The worst a search over all of KaTeX's commands found, side by side and nested. */
const WORST: Record<string, string> = {
  'an accent on each letter': filled('\\vec x'),
  'combining accents': 'e\u0301\u0302'.repeat(1600),
  'nested primes': filled("x^{x^{'}}"),
  'a grid with one long line': `\\begin{matrix}${'&'.repeat(2400)}${'\\\\'.repeat(1200)}\\end{matrix}`,
  'rules between columns': `\\begin{array}{${'c|'.repeat(800)}}${'&'.repeat(800)}${'\\\\'.repeat(1200)}\\end{array}`,
  'arrows of a diagram': `\\begin{CD}${'@V V V'.repeat(800)}\\end{CD}`,
  'sizes and kerning': filled('\\Huge\\Huge 1em1em1em\\TeX '),
}

test.each(Object.entries(WORST))('at its worst a formula ends soon: %s', (_name, latex) => {
  expect(latex.length).toBeLessThanOrEqual(MAX_LENGTH)
  const begun = performance.now()
  const made = html(latex).length
  expect(performance.now() - begun).toBeLessThan(5_000) // some tenths of a second
  expect(made).toBeLessThan(4_000_000)
})

test.each([
  ['\\frac{', '}{x}', 200],
  ['x^{', '}', 200],
  ['\\sqrt{', '}', 200],
  ['\\begin{matrix}', '\\end{matrix}', 100],
  ['\\overbrace{', '}^x', 100],
  ['\\color{red}\\text{', '}', 300],
])('nesting that would crash the browser is not shown: %s', (open, close, times) => {
  expect(fits(drawing(nested(open, close, times)))).toBe(false)
  expect(fits(drawing(nested(open, close, 5)))).toBe(true)
})

test('too many elements are not shown either', () => {
  expect(fits({ children: Array(19_999).fill({}) })).toBe(true)
  expect(fits({ children: Array(20_000).fill({}) })).toBe(false)
})

test('a page affords its formulas until the budget is spent, and none after that', () => {
  const affordable = pageBudget()
  const short = 'a'.repeat(60)
  let drawn = 0
  while (affordable(short)) drawn += 1
  expect(drawn).toBe(600)
  expect(affordable('x')).toBe(false)
  // One that is too long is never drawn, so it costs nothing.
  const other = pageBudget()
  for (let i = 0; i < 50; i += 1) other('x'.repeat(MAX_LENGTH + 1))
  expect(other('x')).toBe(true)
})
