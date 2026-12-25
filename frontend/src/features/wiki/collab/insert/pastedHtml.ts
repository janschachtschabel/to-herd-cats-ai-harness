// What is pasted into the visual editor, made what the page's own Markdown says. A copy of
// the page as people read it holds the drawing of a formula instead of its source, this
// site's addresses in full, and no spaces around images. Done in the browser before the
// editor reads it: the schema, which the collab process shares, knows nothing of it.

const ANNOTATION = 'annotation[encoding="application/x-tex"]' // KaTeX's, MathJax's, Wikipedia's
// Wikipedia's formula: hidden MathML and its picture, or, as browsers copy only what they
// show, the picture alone.
const WIKIPEDIA = '.mwe-math-element'
const PICTURE = 'img[class*="mwe-math-fallback-image"]'

function code(latex: string, block: boolean): Node[] {
  const element = document.createElement('code')
  if (!block) {
    element.textContent = latex.replace(/\s*\n\s*/g, ' ') // a line break is a space there
    return [document.createTextNode('$'), element, document.createTextNode('$')]
  }
  element.className = 'language-math'
  element.textContent = latex
  const pre = document.createElement('pre')
  pre.append(element)
  return [pre]
}

function formulas(content: DocumentFragment): boolean {
  let changed = false
  const put = (drawn: Element, latex: string | null | undefined, block: boolean) => {
    if (!latex?.trim()) return
    drawn.replaceWith(...code(latex.trim(), block))
    changed = true
  }
  for (const drawn of content.querySelectorAll<HTMLElement>('.formula[data-latex]')) {
    put(drawn, drawn.dataset.latex, drawn.classList.contains('formula-block'))
  }
  for (const annotation of content.querySelectorAll(ANNOTATION)) {
    const display = annotation.closest('.katex-display, math[display="block"]')
    const drawn =
      annotation.closest(WIKIPEDIA) ??
      display ??
      annotation.closest('.katex') ??
      annotation.closest('math')
    if (drawn) put(drawn, annotation.textContent, display !== null)
  }
  for (const picture of content.querySelectorAll<HTMLImageElement>(PICTURE)) {
    const block = picture.className.includes('display')
    put(picture.closest(WIKIPEDIA) ?? picture, picture.alt, block)
  }
  return changed
}

/** Links and images of this site lose its name, as the page's own have none. */
function addresses(content: DocumentFragment): boolean {
  const { origin } = window.location
  let changed = false
  for (const element of content.querySelectorAll('a[href], img[src]')) {
    const name = element.matches('img') ? 'src' : 'href'
    const address = element.getAttribute(name)!
    if (!URL.canParse(address)) continue // it has no site's name already
    const url = new URL(address)
    if (url.origin !== origin) continue
    element.setAttribute(name, url.pathname + url.search + url.hash)
    changed = true
  }
  return changed
}

const BLOCKS = 'p, div, li, td, th, h1, h2, h3, h4, h5, h6, blockquote, pre'

/** The text right before or after the image in its paragraph. */
function beside(image: Element, side: 'previousSibling' | 'nextSibling'): string {
  let node: Node = image
  while (!node[side]) {
    const parent = node.parentElement
    if (!parent || parent.matches(BLOCKS)) return ''
    node = parent
  }
  const next = node[side]
  return next instanceof Element && next.matches(BLOCKS) ? '' : (next.textContent ?? '')
}

/** Browsers leave out the spaces beside an image that stands on a line of its own, as a
 *  page's do; between words they are put back. */
function spaces(content: DocumentFragment): boolean {
  let changed = false
  for (const image of content.querySelectorAll('img[src^="/"]')) {
    if (/[^\s([{„“"'‚‘«]$/u.test(beside(image, 'previousSibling'))) {
      image.before(' ')
      changed = true
    }
    if (/^[\p{L}\p{N}([{„]/u.test(beside(image, 'nextSibling'))) {
      image.after(' ')
      changed = true
    }
  }
  return changed
}

export function pastedHtml(html: string): string {
  if (html.includes('data-pm-slice')) return html // copied in the editor: faithful already
  const template = document.createElement('template') // inert: nothing in it runs or loads
  template.innerHTML = html
  const steps = [formulas, addresses, spaces]
  const changed = steps.map((step) => step(template.content)).includes(true)
  return changed ? template.innerHTML : html
}
