import type { Library } from './katex'
import { fits, MAX_LENGTH, settings } from './limits'
import { inTurn } from './turns'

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

/** The formula as KaTeX would draw it, not in the page yet; null when it is beyond what
 *  one may cost. `strict`: throws where KaTeX does not understand it, which else stays as
 *  written, marked as an error. */
function drawn(katex: Library, latex: string, block: boolean, strict: boolean) {
  const drawing = katex.__renderToDomTree(latex, {
    ...settings(katex, block),
    throwOnError: strict,
  })
  return fits(drawing) ? drawing : null
}

/** Whether the formula can be shown (some only on a line of their own, `block`); true as
 *  well when KaTeX could not be loaded, as nothing can be said against it then. */
export async function understood(latex: string, block: boolean): Promise<boolean> {
  if (latex.length > MAX_LENGTH) return false
  let katex: Library
  try {
    katex = await load()
  } catch {
    return true
  }
  try {
    return drawn(katex, latex, block, true) !== null
  } catch {
    return false
  }
}

/** What each element is to show, for a turn that comes late. */
const shown = new WeakMap<HTMLElement, object>()

/** Shows the formula in the element. Until KaTeX is there and it is its turn, the element
 *  keeps the formula drawn there before, or shows the source; the source for good when
 *  KaTeX does not come or the formula costs too much. */
export function showFormula(element: HTMLElement, latex: string, block: boolean) {
  const wanted = {}
  shown.set(element, wanted)
  const draw = (katex: Library) => {
    if (shown.get(element) !== wanted) return
    try {
      const drawing = drawn(katex, latex, block, false)
      if (drawing) return element.replaceChildren(drawing.toNode())
    } catch {
      // Nested beyond KaTeX's own means.
    }
    element.textContent = latex
  }
  /** Its turn came later: nothing is drawn for an element that left the page meanwhile. */
  const drawLater = (katex: Library) => () => {
    if (element.isConnected) draw(katex)
  }
  const wait = () => {
    if (!element.querySelector('.katex')) element.textContent = latex
  }
  if (latex.length > MAX_LENGTH) element.textContent = latex
  else if (library) {
    if (!inTurn(() => draw(library!), drawLater(library))) wait()
  } else {
    wait()
    load().then(
      (katex) => void inTurn(drawLater(katex)),
      () => {}, // the source stands there
    )
  }
}
