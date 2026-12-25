// Where a formula stands in a line of text: `` $`x^2`$ ``, as GitHub and GitLab write it.
// One rule for the page view and the visual editor. A bare `$` never makes a formula, so
// "5 $ und 10 $" stays what it is.

/** The language of a code block that is a formula on a line of its own. */
export const FORMULA_BLOCK = 'math'

/** A piece of a line: text, code, or null for anything else (an image, a line break). */
export type Piece = {
  text: string
  code: boolean
  /** What else is on it (bold, a link, …); a formula's three pieces agree. */
  marks?: string
} | null

/** The indexes of the code pieces that are formulas: a `$` right before and right after.
 *  Read from the left; a `$` belongs to one formula only. */
export function formulasIn(pieces: readonly Piece[]): number[] {
  const found: number[] = []
  let taken = -1 // the piece whose first `$` ended the formula before
  pieces.forEach((code, i) => {
    const before = pieces[i - 1]
    const after = pieces[i + 1]
    if (!code?.code || !code.text.trim() || !before || !after || before.code || after.code) return
    if (before.marks !== code.marks || after.marks !== code.marks) return
    if (!before.text.endsWith('$') || !after.text.startsWith('$')) return
    if (taken === i - 1 && before.text.length === 1) return
    found.push(i)
    taken = i + 1
  })
  return found
}
