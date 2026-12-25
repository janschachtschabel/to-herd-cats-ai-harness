// Ported-from: to-herd-cats-ai@46352bb:frontend/src/features/wiki/markdown-utils.ts
import { linkText, replaceWikiLinks } from '@collab/wikilinks.mjs'

/** `[[Title]]` → a link to the page of that title (`wiki:<path>`), or to
 *  `wiki-missing:<title>` when no page has it. Found in the page's text only, never in
 *  code, HTML or a link (one rule with the live editor, collab/wikilinks.mjs). */
export function resolveWikiLinks(markdown: string, lookup: Map<string, string>): string {
  return replaceWikiLinks(markdown, ({ title }) => {
    const path = lookup.get(title.toLowerCase())
    return path
      ? `[${linkText(title)}](wiki:${encodeURIComponent(path)})`
      : `[${linkText(title)}](wiki-missing:${encodeURIComponent(title)})`
  })
}

const ALLOWED_PROTOCOLS = new Set(['http:', 'https:', 'mailto:'])

/** Links and images only to http, https, mailto and relative targets; anything else
 *  (javascript:, data:, …) becomes '' and is rendered as plain text. */
export function safeUrl(url: string): string {
  const trimmed = url.trim()
  const colon = trimmed.indexOf(':')
  const firstStop = trimmed.search(/[/?#]/)
  const relative = colon === -1 || (firstStop !== -1 && firstStop < colon)
  if (relative) return trimmed
  return ALLOWED_PROTOCOLS.has(trimmed.slice(0, colon + 1).toLowerCase()) ? trimmed : ''
}
