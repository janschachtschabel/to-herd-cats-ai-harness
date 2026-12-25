// What a wiki link says, as Obsidian writes it: `[[Page#Part|Words]]`.
import { headingId } from '../headingId'
import { pageNamed } from './names'

export interface PageLink {
  words: string
  /** `wiki:<path>#<id>`, `wiki-missing:<title>`, or `#<id>` on the same page. */
  href: string
}

/** The id of a part of a page: a heading (`#Teil#Unterteil` names the last), or a block
 *  marked `^name`. */
export function partId(part: string): string {
  const last = part.replace(/^.*#/, '').trim()
  return last.startsWith('^') ? last : headingId(last)
}

/** The address of the page `target` with the part's id; `missing` when there is none. */
export function pageHref(target: string, part: string, names: Map<string, string>): string {
  const anchor = part ? `#${encodeURIComponent(partId(part))}` : ''
  if (!target.trim()) return anchor
  const path = pageNamed(target, names)
  return path === undefined
    ? `wiki-missing:${encodeURIComponent(target.trim())}`
    : `wiki:${encodeURIComponent(path)}${anchor}`
}

/** A wiki link's inner text read; a page titled just so comes first (`C#`, `a|b`). */
export function readPageLink(inner: string, names: Map<string, string>): PageLink {
  if (names.has(inner.toLowerCase())) return { words: inner, href: pageHref(inner, '', names) }
  const bar = inner.indexOf('|')
  const target = bar === -1 ? inner : inner.slice(0, bar).trim()
  const alias = bar === -1 ? '' : inner.slice(bar + 1).trim()
  if (names.has(target.toLowerCase()))
    return { words: alias || target, href: pageHref(target, '', names) }
  const hash = target.indexOf('#')
  const page = hash === -1 ? target : target.slice(0, hash)
  const part = hash === -1 ? '' : target.slice(hash + 1)
  const words = [page, ...part.split('#')].map((word) => word.trim()).filter(Boolean)
  return { words: alias || words.join(' > ') || inner, href: pageHref(page, part, names) }
}
