// Formulas in a page's Markdown, for react-markdown: `` $`x^2`$ `` and code blocks of the
// language `math` become `<span data-formula="inline|block">` holding the source, which
// `MarkdownContent` shows as a `Formula`. What is beyond the page's budget stays code.
import type { Code, InlineCode, Parent, Root, RootContent, Text } from 'mdast'
import { FORMULA_BLOCK, formulasIn, type Piece } from './find'
import { pageBudget } from './limits'

function formula(value: string, kind: 'inline' | 'block'): Text {
  const data = {
    hName: 'span',
    hProperties: { dataFormula: kind },
    hChildren: [{ type: 'text', value }],
  }
  return { type: 'formula', data } as unknown as Text // a node of our own
}

const pieceOf = (node: RootContent): Piece =>
  node.type === 'text' || node.type === 'inlineCode'
    ? { text: node.value, code: node.type === 'inlineCode' }
    : null

function walk(parent: Parent, affordable: (latex: string) => boolean) {
  const children = parent.children as RootContent[]
  for (const index of formulasIn(children.map(pieceOf))) {
    const { value } = children[index] as InlineCode
    if (!affordable(value)) continue
    const before = children[index - 1] as Text
    const after = children[index + 1] as Text
    before.value = before.value.slice(0, -1)
    after.value = after.value.slice(1)
    children[index] = formula(value, 'inline')
  }
  children.forEach((child, index) => {
    if (child.type === 'code' && child.lang === FORMULA_BLOCK && child.value.trim()) {
      if (affordable(child.value)) children[index] = formula((child as Code).value, 'block')
    } else if ('children' in child) walk(child, affordable)
  })
}

export function remarkFormulas() {
  return (tree: Root) => walk(tree, pageBudget())
}
