// What a formula, and all of a page's together, may cost. A page is another person's
// text, so nothing in a formula may open an address, load a file or keep the browser
// busy. KaTeX alone does not see to that: its `maxExpand` counts the uses of a macro, not
// what they make, and 200 fractions in one another (2,000 characters) crash a tab when it
// lays them out. The numbers come from a search over every command KaTeX 0.19 knows: at
// 5,000 characters its worst formula takes some tenths of a second.
import type Katex from 'katex'

/** Characters of a formula; a longer one stays its source. */
export const MAX_LENGTH = 5_000
/** How deep the drawn elements nest: a fraction in a fraction takes seven levels;
 *  browsers crash from about 1,000 on. */
const MAX_DEPTH = 300
/** Elements of one drawn formula; 5,000 ordinary characters make about 6,000. */
const MAX_ELEMENTS = 20_000

/** What the formulas of a page, a preview or an editor may cost together (some 900 short
 *  ones; the worst such page measured keeps the browser busy for some seconds, once): their
 *  characters, and this for each. */
const PAGE_BUDGET = 60_000
const EACH = 40

/** Asked for each formula in the page's order: whether it is still drawn. After the first
 *  one that is not, all others stay their source too. */
export function pageBudget(): (latex: string) => boolean {
  let left = PAGE_BUDGET
  return ({ length }) => {
    if (length <= MAX_LENGTH) left -= length + EACH // a longer one is never drawn
    return left >= 0
  }
}

/** An element of what KaTeX is about to draw. */
export interface Drawing {
  children?: Drawing[]
}

/** Whether a drawing may stand in the page. */
export function fits(root: Drawing): boolean {
  let count = 0
  let level: Drawing[] = [root]
  for (let depth = 0; level.length > 0; depth += 1) {
    count += level.length
    if (depth > MAX_DEPTH || count > MAX_ELEMENTS) return false
    level = level.flatMap(({ children }) => children ?? [])
  }
  return true
}

/** The commands that define something, or write to the browser's console. */
const REFUSED = [
  ...['def', 'gdef', 'edef', 'xdef', 'let', 'futurelet', 'global', 'long'],
  ...['newcommand', 'renewcommand', 'providecommand', 'message', 'errmessage', 'show'],
]

/** What a macro of KaTeX's is given. */
interface Context {
  consumeArg: () => { tokens: object[] }
  macros: {
    get: (name: string) => unknown
    set: (name: string, value: unknown, global: boolean) => void
  }
}
type Macros = NonNullable<NonNullable<Parameters<typeof Katex.render>[2]>['macros']>

const TAG = '\\df@tag' // where KaTeX looks for a line's `\tag`

/** KaTeX's settings for one formula. The definitions are refused in KaTeX's own table of
 *  macros, so they are met exactly where KaTeX reads them, however they are written. */
export function settings(katex: typeof Katex, block: boolean) {
  const refuse = (name: string) => () => {
    throw new katex.ParseError(`\\${name} is not allowed here`)
  }
  const macros = {
    ...Object.fromEntries(REFUSED.map((name) => [`\\${name}`, refuse(name)])),
    // These two are KaTeX's own, which it writes with `\gdef`. A tag is given out once:
    // named again and again, it would multiply as a definition does.
    '\\nonumber': (context: Context) => {
      context.macros.set('\\@eqnsw', '0', true)
      return ''
    },
    '\\tag@literal': (context: Context) => {
      if (context.macros.get(TAG)) throw new katex.ParseError('Multiple \\tag')
      const body = context.consumeArg().tokens
      let tokens = [{ text: '}' }, ...body, { text: '{' }, { text: '\\text' }] // last first
      const once = () => {
        const given = tokens
        tokens = []
        return { tokens: given, numArgs: 0 }
      }
      context.macros.set(TAG, once, true)
      return ''
    },
  }
  return {
    trust: false,
    maxSize: 20,
    maxExpand: 500,
    strict: 'ignore',
    displayMode: block,
    macros: macros as unknown as Macros,
  } as const
}
