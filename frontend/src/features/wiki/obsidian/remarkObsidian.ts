// Obsidian's own signs in a page's Markdown, for react-markdown and the table of contents:
// callouts, `==highlights==`, `%%comments%%` (not shown), block marks (` ^name`) and links
// to other notes (`[x](Folder/Note.md)`). Code never holds any of them.
import { calloutOf, quoteBlocks } from '@collab/callout.mjs'
import type { Blockquote, Link, Parent, PhrasingContent, Root, RootContent, Text } from 'mdast'
import { pageHref } from './links'

type Node = RootContent
const COMMENT = '%%'
const NOTE = /^(?![a-z][a-z0-9+.-]*:|[/#?])([^?#]*\.md)(?:#(.*))?$/i
const BLOCK_MARK = /(^|\s)\^(?=[\w-]*[a-z])([a-z0-9-]{2,})$/i
const text = (value: string): Text => ({ type: 'text', value })
const isText = (node: Node | undefined): node is Text => node?.type === 'text'
const hasChildren = (node: Node): node is Node & Parent => 'children' in node

interface Sign {
  written: string
  opens: boolean
  closes: boolean
}
type Piece = { node: Node } | { sign: Sign }

/** The children with every sign in their texts apart: read once, however many there are. */
function pieces(children: Node[], sign: RegExp, read: (before: string, after: string) => Sign) {
  return children.flatMap((node): Piece[] => {
    if (!isText(node)) return [{ node }]
    const out: Piece[] = []
    let last = 0
    for (const match of node.value.matchAll(sign)) {
      const end = match.index + match[0].length
      if (match.index > last) out.push({ node: text(node.value.slice(last, match.index)) })
      out.push({
        sign: read(node.value.slice(0, match.index).slice(-2), node.value.slice(end, end + 2)),
      })
      last = end
    }
    if (last === 0) return [{ node }]
    if (last < node.value.length) out.push({ node: text(node.value.slice(last)) })
    return out
  })
}

/** The pieces with everything between a sign that opens and the next that closes made
 *  into what `wrap` says; a sign without a partner is text again. */
function paired(all: Piece[], wrap: (between: Node[]) => Node[]): Node[] {
  const plain = (piece: Piece): Node => ('node' in piece ? piece.node : text(piece.sign.written))
  const lastClose = all.findLastIndex((piece) => 'sign' in piece && piece.sign.closes)
  const out: Node[] = []
  for (let i = 0; i < all.length; i++) {
    const piece = all[i] as Piece
    if (!('sign' in piece) || !piece.sign.opens || i >= lastClose) {
      out.push(plain(piece))
      continue
    }
    let end = i + 1
    while (end < lastClose) {
      const other = all[end] as Piece
      if ('sign' in other && other.sign.closes) break
      end++
    }
    out.push(...wrap(all.slice(i + 1, end).map(plain)))
    i = end
  }
  return out
}

function withoutComments(children: Node[]): Node[] {
  const sign: Sign = { written: COMMENT, opens: true, closes: true }
  return paired(
    pieces(children, /%%/g, () => sign),
    () => [],
  )
}

const WORD_BEFORE = /[\p{L}\p{N}]$/u
const WORD_AFTER = /^[\p{L}\p{N}]/u

/** `==words==`, the signs at the edge of words, so that `a == b` and `a==b` stay. */
function highlighted(children: Node[]): Node[] {
  const read = (before: string, after: string): Sign => ({
    written: '==',
    opens: !WORD_BEFORE.test(before) && !/^\s/.test(after),
    closes: !WORD_AFTER.test(after) && !/\s$/.test(before),
  })
  const mark = (between: Node[]) =>
    ({ type: 'emphasis', children: between, data: { hName: 'mark' } }) as Node
  return paired(pieces(children, /(?<!=)==(?!=)/g, read), (between) =>
    between.length ? [mark(between)] : [text('====')],
  )
}

/** Takes ` ^name` from the end of a block; `owner`, the block or its list item, gets the id. */
function markedBlock(node: Node & Parent, owner: Parent) {
  const last = node.children.at(-1) as Node | undefined
  const match = isText(last) ? BLOCK_MARK.exec(last.value) : null
  if (!match || !isText(last)) return
  last.value = last.value.slice(0, match.index)
  owner.data = { ...owner.data, hProperties: { ...owner.data?.hProperties, id: `^${match[2]}` } }
}

function callout(node: Blockquote) {
  const mark = calloutOf(node)
  if (!mark) return
  const [head, ...body] = quoteBlocks(node) as [Parent, ...Blockquote['children']]
  const first = head.children[0] as Text
  first.value = first.value.slice(mark.length).trimStart()
  const named = head.children.length > 1 || first.value !== ''
  if (!named) first.value = mark.kind.charAt(0).toUpperCase() + mark.kind.slice(1)
  const folds = mark.fold !== ''
  head.data = {
    hName: folds ? 'summary' : 'p',
    hProperties: { className: ['callout-title'] },
  }
  node.children = [head as Blockquote['children'][number], ...body]
  node.data = {
    hName: folds ? 'details' : 'div',
    hProperties: {
      className: ['callout'],
      dataCallout: mark.kind,
      ...(mark.fold === '+' ? { open: true } : {}),
    },
  }
}

/** Where a comment opened in the paragraph and not closed there starts, else -1. */
const openAt = (node: Node): number =>
  node.type === 'paragraph'
    ? node.children.findIndex((child) => isText(child) && child.value.includes(COMMENT))
    : -1

/** Blocks between a paragraph that opens a comment and the one that closes it. One that
 *  is never closed stays as written. */
function withoutLongComments(children: Node[]): Node[] {
  const signs = children.flatMap((child, i) => (openAt(child) === -1 ? [] : [i]))
  if (signs.length < 2) return children
  const out: Node[] = []
  let from = 0
  for (let i = 0; i + 1 < signs.length; i += 2) {
    const [start, end] = signs.slice(i, i + 2) as [number, number]
    const [first, last] = [children[start], children[end]] as [Node, Node]
    out.push(...children.slice(from, start), ...side(first, 0), ...side(last, 1))
    from = end + 1
  }
  return [...out, ...children.slice(from)]
}

/** The paragraph's part before (0) or after (1) its `%%`; none when that is empty. */
function side(node: Node, which: 0 | 1): Node[] {
  const { children, ...own } = node as Node & Parent
  const at = openAt(node)
  const value = (children[at] as Text).value.split(COMMENT)[which] ?? ''
  const rest = which === 0 ? children.slice(0, at) : children.slice(at + 1)
  const words = value.trim() ? [text(value)] : []
  const kept = which === 0 ? [...rest, ...words] : [...words, ...rest]
  return kept.length ? [{ ...own, children: kept } as Node] : []
}

function noteLink(node: Link, names: Map<string, string>) {
  const match = NOTE.exec(node.url)
  if (!match) return
  try {
    node.url = pageHref(
      decodeURIComponent(match[1] ?? ''),
      decodeURIComponent(match[2] ?? ''),
      names,
    )
  } catch {
    // An address with a broken escape stays as written.
  }
}

function walk(parent: Parent, names?: Map<string, string>) {
  let children = parent.children as Node[]
  for (const child of children)
    if (child.type === 'paragraph')
      child.children = withoutComments(child.children) as PhrasingContent[]
  children = withoutLongComments(children).filter(
    (child) => child.type !== 'paragraph' || child.children.length > 0,
  )
  parent.children = highlighted(withoutComments(children)) as PhrasingContent[]
  for (const child of parent.children as Node[]) {
    if (child.type === 'blockquote') callout(child)
    if (child.type === 'link' && names) noteLink(child, names)
    if (child.type === 'paragraph' || child.type === 'heading')
      markedBlock(child, parent.type === 'listItem' ? parent : child)
    if (hasChildren(child)) walk(child, names)
  }
}

/** `names`: every name of a page → its path (`pageNames`), for links to other notes. */
export function remarkObsidian({ names }: { names?: Map<string, string> } = {}) {
  return (tree: Root) => walk(tree, names)
}
