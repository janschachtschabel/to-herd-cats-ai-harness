/** The server's marks around a hit; a snippet keeps them (`Highlight` shows them). */
const HIT = /[⟦⟧]/

/** `[text](address)` and `![text](address)` read as their text, unless the hit lies in
 *  the address: then the reader sees where. */
function linkTexts(line: string): string {
  return line
    .replace(/!?\[\[([^\]|\n]*)(?:\|([^\]\n]*))?\]\]/g, (_, target: string, text?: string) =>
      text && !HIT.test(target) ? text : target,
    )
    .replace(/!?\[([^\]\n]*)\]\(([^)\n]*)\)/g, (whole, text: string, address: string) =>
      HIT.test(address) ? whole : text,
    )
}

/** What the server puts between two pieces of one text (`FragmentDelimiter`). */
const BETWEEN = ' … '

/** A piece is cut out of its text at any word, also within a mention, a link or a wiki
 *  link. What is left of one at either end reads as its name: never brackets, an id or half
 *  an address, unless the hit lies in it. */
function mended(piece: string): string {
  return (
    piece
      .replace(/^([^[\]()\n]*)\]\(([^)\n]*)\)/, (whole, text: string, address: string) =>
        HIT.test(address) ? whole : text,
      )
      .replace(/^\(?(?:(?:user|agent)?:)?[\da-f-]*[\da-f]{12}\)\s*/i, '')
      // Cut within an id's last group: letters and digits together, so that no number goes.
      .replace(/^(?=[a-f]*\d)(?=\d*[a-f])[\da-f]{6,11}\)/i, '')
      .replace(/^(?:[^[\]|\n]*\|)?([^[\]|\n]*)\]\]/, '$1')
      .replace(/([@!]?)\[([^\]\n]*)\]\(([^)\n]*)$/, (whole, sign: string, text: string, address) =>
        HIT.test(address) ? whole : (sign === '@' ? sign : '') + text,
      )
      .replace(/@\[([^\]\n]*)\]?$/, '@$1')
      .replace(/!?\[\[([^\]|\n]*)(?:\|([^\]\n]*))?\]?$/, (_, target: string, text?: string) =>
        text && !HIT.test(target) ? text : target,
      )
  )
}

/** A table's row: its cells with a dot between them; the line of dashes says nothing. */
function row(line: string): string {
  if ((line.match(/\|/g)?.length ?? 0) < 2 || line.includes('||')) return line
  return line
    .split('|')
    .map((cell) => cell.trim())
    .filter((cell) => cell && !/^:?-{2,}:?$/.test(cell))
    .join(' · ')
}

/** Bold, italic and struck text as its words. A sign inside a word or a path is none
 *  (`2**10`, `src/**\/x.ts`, `snake_case`); a bold one alone at a word's edge is what the
 *  cut left of a pair. */
function withoutMarks(text: string): string {
  return (
    text
      .replace(/(^|[^\p{L}\d/*])\*\*(?=\S)(.*?\S)\*\*(?!\/)/gu, '$1$2')
      .replace(/(^|\s)\*\*(?=[^\s/])|(?<=[^\s/])\*\*(?=[\s.,;:!?)]|$)/g, '$1')
      .replace(/(^|[\s(⟦])\*(?=\S)([^*\n]*\S)\*/g, '$1$2')
      .replace(/(^|[\s(⟦])(__?)(?=[^\s_])([^\n]*?[^\s_])\2(?![\p{L}\d_])/gu, '$1$3')
      .replace(/~~|`+/g, '')
      // A line break written as a sign, but not a drive (`C:\`).
      .replace(/(?<![:\\])\\(?=\s|$)/g, '')
      .replace(/\\([\\`*_{}[\]()#+\-.!|<>~])/g, '$1')
  )
}

/** A search snippet of Markdown as plain text, one line: without the signs that only
 *  shape a page (headings, bold, code, lists, tables, link addresses). A snippet is cut
 *  out of its text, so a sign may stand alone; what is no sign stays as written. */
export function plainSnippet(markdown: string): string {
  return markdown
    .split(BETWEEN)
    .map(mended)
    .join(BETWEEN)
    .split('\n')
    .map((line) =>
      row(linkTexts(line))
        // The kind of a callout, as Obsidian writes it.
        .replace(/(^|>)(\s*)\[![a-z]+\][+-]?(?=\s|$)/gi, '$1')
        .replace(/^\s*(?:>\s?)*(?:#{1,6}\s+|[-*+]\s+(?:\[[ xX]\]\s+)?)?/, '')
        .replace(/^\s*(?:-{3,}|\*{3,}|`{3,}\S*)\s*$/, '')
        .split(/(`+[^`]*`+)/)
        .map((part, i) => (i % 2 ? part.replace(/`/g, '') : withoutMarks(part)))
        .join('')
        .trim(),
    )
    .filter(Boolean)
    .join(' ')
}
