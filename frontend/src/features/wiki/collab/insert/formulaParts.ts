/** The dialog's building blocks: what each writes; `□` is where one writes on. */
export const FORMULA_PARTS = [
  { id: 'fraction', shows: '\\frac{a}{b}', writes: '\\frac{□}{}' },
  { id: 'root', shows: '\\sqrt{x}', writes: '\\sqrt{□}' },
  { id: 'power', shows: 'x^2', writes: '^{□}' },
  { id: 'index', shows: 'x_1', writes: '_{□}' },
  { id: 'times', shows: '\\cdot', writes: '\\cdot □' },
  { id: 'sum', shows: '\\sum', writes: '\\sum_{□}^{}' },
  { id: 'integral', shows: '\\int', writes: '\\int_{□}^{}' },
  { id: 'atMost', shows: '\\le', writes: '\\le □' },
  { id: 'atLeast', shows: '\\ge', writes: '\\ge □' },
  { id: 'unequal', shows: '\\ne', writes: '\\ne □' },
  { id: 'about', shows: '\\approx', writes: '\\approx □' },
  { id: 'pi', shows: '\\pi', writes: '\\pi □' },
  { id: 'words', shows: '\\text{Text}', writes: '\\text{□}' },
] as const

/** The part put in place of the selection, which it takes in where one writes on;
 *  `caret` is behind that. */
export function withPart(value: string, from: number, to: number, writes: string) {
  const [before = '', after = ''] = writes.split('□')
  const start = value.slice(0, from) + before + value.slice(from, to)
  return { value: start + after + value.slice(to), caret: start.length }
}
