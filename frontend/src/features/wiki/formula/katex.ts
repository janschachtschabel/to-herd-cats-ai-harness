// KaTeX with its styles and fonts: a chunk of its own, loaded once a formula is shown.
import 'katex/dist/katex.min.css'
import katex from 'katex'
import type { Drawing } from './limits'

/** KaTeX, with the one step of `render` its types leave out: the drawing before it is put
 *  into the page, so that `fits` can look at it. */
export type Library = typeof katex & {
  __renderToDomTree: (
    latex: string,
    options: Parameters<typeof katex.render>[2],
  ) => Drawing & { toNode: () => Node }
}

export default katex as Library
