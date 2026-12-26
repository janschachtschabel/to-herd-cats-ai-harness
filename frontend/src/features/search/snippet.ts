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

/** A table's row: its cells with a dot between them; the line of dashes says nothing. */
function row(line: string): string {
  if ((line.match(/\|/g)?.length ?? 0) < 2 || line.includes('||')) return line
  return line
    .split('|')
    .map((cell) => cell.trim())
    .filter((cell) => cell && !/^:?-{2,}:?$/.test(cell))
    .join(' · ')
}

/** A search snippet of Markdown as plain text, one line: without the signs that only
 *  shape a page (headings, bold, code, lists, tables, link addresses). A snippet is cut
 *  out of its text, so a sign may stand alone; what is no sign stays as written. */
export function plainSnippet(markdown: string): string {
  return markdown
    .split('\n')
    .map((line) =>
      row(linkTexts(line))
        .replace(/^\s*(?:>\s?)*(?:#{1,6}\s+|[-*+]\s+(?:\[[ xX]\]\s+)?)?/, '')
        .replace(/^\s*(?:-{3,}|\*{3,}|`{3,}\S*)\s*$/, '')
        .replace(/\*\*|~~|`+/g, '')
        .replace(/(^|[\s(⟦])\*(?=\S)([^*\n]*\S)\*/g, '$1$2')
        .replace(/\\([\\`*_{}[\]()#+\-.!|<>~])/g, '$1')
        .trim(),
    )
    .filter(Boolean)
    .join(' ')
}
