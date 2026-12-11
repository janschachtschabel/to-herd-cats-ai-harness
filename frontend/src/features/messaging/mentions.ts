/** Mentions in a message's Markdown are structured: `@[Name](user:<id>)` (plan M3,
 *  decision 4), an agent's `@[Name](agent:<id>)` (plan M6). The ids are sent along as
 *  `mentions`; the server decides who is told and which agent is asked. */

import { codeRanges, inCode } from './codeRanges'

const TOKEN = /@\[([^\]\n]*)\]\((?:user|agent):([0-9a-fA-F-]{36})\)/g

/** What `@` starts while one is typing: up to 40 characters, no spaces or brackets. */
const TYPING = /(^|[\s(])@([^\s@[\]()]{0,40})$/

export interface Mentioned {
  id: string
  name: string
  /** An agent's mention is marked as such; anything else is a person's. */
  type?: string
}

/** The token for a person or agent; brackets in a name would end it early, so they go. */
export function mentionToken(person: Mentioned): string {
  const kind = person.type === 'agent' ? 'agent' : 'user'
  return `@[${person.name.replace(/[[\]\n]/g, '')}](${kind}:${person.id})`
}

/** The people a text mentions, each once, in order of appearance; a token in code
 *  (a mail's text taken over stands in a fence) mentions nobody. */
export function mentionsIn(text: string): Mentioned[] {
  const seen = new Map<string, Mentioned>()
  const matches = [...text.matchAll(TOKEN)]
  const code = matches.length > 0 ? codeRanges(text) : []
  for (const match of matches) {
    if (inCode(code, match.index)) continue
    const id = match[2]!.toLowerCase()
    if (!seen.has(id)) seen.set(id, { id, name: match[1]! })
  }
  return [...seen.values()]
}

/** The `@query` being typed just before `caret`, if any. */
export function typedMention(text: string, caret: number): { start: number; query: string } | null {
  const match = TYPING.exec(text.slice(0, caret))
  if (!match) return null
  const query = match[2] ?? ''
  return { start: caret - query.length - 1, query }
}

/** Replaces the typed `@query` (from `start` to `caret`) with the person's token. */
export function insertMention(
  text: string,
  start: number,
  caret: number,
  person: Mentioned,
): { text: string; caret: number } {
  const token = `${mentionToken(person)} `
  return {
    text: text.slice(0, start) + token + text.slice(caret),
    caret: start + token.length,
  }
}

/** The Markdown `MessageMarkdown` renders: the "@" goes into a token's link text, so
 *  the name reads as one chip; a token in code stays as written (plan M11 task 14). */
export function asChips(markdown: string): string {
  if (markdown.search(TOKEN) < 0) return markdown
  const code = codeRanges(markdown)
  return markdown.replace(TOKEN, (token: string, name: string, _id: string, at: number) =>
    inCode(code, at) ? token : `[@${name}](${token.slice(token.lastIndexOf('(') + 1, -1)})`,
  )
}

/** A short text for lists and notices: mention tokens read as `@Name`. */
export function plainMentions(text: string): string {
  return text.replace(TOKEN, (_, name: string) => `@${name}`)
}
