import type Katex from 'katex'

type Library = typeof Katex

let library: Library | null = null
let loading: Promise<Library> | null = null

function load(): Promise<Library> {
  loading ??= import('./katex').then(
    (module) => (library = module.default),
    (error: unknown) => {
      loading = null // the next formula asks again
      throw error
    },
  )
  return loading
}

// A page is another person's text: nothing in a formula may open an address, load a
// file, grow over the page or keep the browser busy.
const LIMITS = { trust: false, maxSize: 20, maxExpand: 500, strict: 'ignore' } as const
const MAX_LENGTH = 5_000

/** Whether KaTeX understands the formula; true as well when it could not be loaded, as
 *  nothing can be said against the formula then. */
export async function understood(latex: string): Promise<boolean> {
  if (latex.length > MAX_LENGTH) return false
  try {
    const katex = await load()
    try {
      katex.renderToString(latex, { ...LIMITS, throwOnError: true })
      return true
    } catch {
      return false
    }
  } catch {
    return true
  }
}

function draw(katex: Library, element: HTMLElement, latex: string, block: boolean) {
  try {
    // What it does not understand stays as written, marked as an error.
    katex.render(latex, element, { ...LIMITS, displayMode: block, throwOnError: false })
  } catch {
    element.textContent = latex
  }
}

const shown = new WeakMap<HTMLElement, string>()

/** Shows the formula in the element: its source until KaTeX is there, and for good when
 *  it does not come or the formula is too long. */
export function showFormula(element: HTMLElement, latex: string, block: boolean) {
  shown.set(element, latex)
  if (library && latex.length <= MAX_LENGTH) return draw(library, element, latex, block)
  element.textContent = latex
  if (latex.length > MAX_LENGTH) return
  load().then(
    (katex) => {
      if (shown.get(element) === latex) draw(katex, element, latex, block)
    },
    () => {}, // the source stands there
  )
}
