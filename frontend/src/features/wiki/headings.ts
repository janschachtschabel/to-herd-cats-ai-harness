// The headings of a page (h1–h3) from its parsed Markdown: one rule for the ids the page
// draws (`remarkHeadingIds`) and for the table of contents (`extractHeadings`), so every
// entry says what the page shows and leads to it.
import type { Heading as HeadingNode, Nodes, Parent, Root } from 'mdast'
import { fromMarkdown } from 'mdast-util-from-markdown'
import { gfmFromMarkdown } from 'mdast-util-gfm'
import { gfm } from 'micromark-extension-gfm'
import { remarkFormulas } from './formula/remarkFormulas'
import { resolveWikiLinks } from './markdown'

/** A piece of a heading: words, or a formula to be drawn. */
export type HeadingPart = string | { latex: string }

export interface Heading {
  level: 1 | 2 | 3
  parts: HeadingPart[]
  id: string
}

const UMLAUTS: Record<string, string> = { ä: 'ae', ö: 'oe', ü: 'ue', ß: 'ss' }

export function headingId(text: string): string {
  return text
    .toLowerCase()
    .replace(/[äöüß]/g, (c) => UMLAUTS[c] ?? c)
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
}

/** What the page shows of the node, in words and formulas (`remarkFormulas`' nodes). */
function partsOf(node: Nodes): HeadingPart[] {
  if ((node.type as string) === 'formula') {
    const [source] = node.data?.hChildren ?? []
    return source?.type === 'text' ? [{ latex: source.value }] : []
  }
  if (node.type === 'break') return [' ']
  if (node.type === 'image') return [node.alt ?? '']
  if ('value' in node) return [node.value]
  return 'children' in node ? node.children.flatMap(partsOf) : []
}

const isShown = (node: Nodes): node is HeadingNode => node.type === 'heading' && node.depth <= 3

function eachHeading(parent: Parent, found: (node: HeadingNode, parts: HeadingPart[]) => void) {
  for (const child of parent.children) {
    if (isShown(child)) found(child, partsOf(child))
    else if ('children' in child) eachHeading(child, found)
  }
}

/** Every h1–h3 gets the id of its words; a second one of the same words `-2` and so on. */
export function remarkHeadingIds() {
  return (tree: Root) => {
    const taken = new Set<string>()
    eachHeading(tree, (node, parts) => {
      const words = parts.map((part) => (typeof part === 'string' ? part : part.latex))
      const name = headingId(words.join('')) || 'section'
      let id = name
      for (let n = 2; taken.has(id); n++) id = `${name}-${n}`
      taken.add(id)
      node.data = { ...node.data, hProperties: { ...node.data?.hProperties, id } }
    })
  }
}

/** The page's own headings (none of a quote or a list), in order: its table of contents. */
export function extractHeadings(markdown: string, lookup?: Map<string, string>): Heading[] {
  const tree = fromMarkdown(lookup ? resolveWikiLinks(markdown, lookup) : markdown, {
    extensions: [gfm()],
    mdastExtensions: [gfmFromMarkdown()],
  })
  remarkFormulas()(tree)
  remarkHeadingIds()(tree)
  return tree.children.filter(isShown).flatMap((node) => {
    const parts = partsOf(node)
    if (parts.every((part) => typeof part === 'string' && !part.trim())) return []
    const id = String(node.data?.hProperties?.id)
    return [{ level: node.depth as 1 | 2 | 3, parts, id }]
  })
}
