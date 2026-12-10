import { fromMarkdown } from 'mdast-util-from-markdown'
import { gfmFromMarkdown } from 'mdast-util-gfm'
import { gfm } from 'micromark-extension-gfm'

type MdNode = {
  type: string
  children?: MdNode[]
  position?: { start: { offset?: number }; end: { offset?: number } }
}

/** Where a message's Markdown holds code (fenced, indented or inline), as GFM reads it
 *  (`MessageMarkdown`'s renderer): what lies there is text, never a mention. A mail
 *  taken over into a thread (plan M11 task 14) stands in a fence. */
export function codeRanges(markdown: string): Array<[number, number]> {
  const ranges: Array<[number, number]> = []
  const walk = (node: MdNode) => {
    if (node.type === 'code' || node.type === 'inlineCode') {
      const start = node.position?.start.offset
      const end = node.position?.end.offset
      if (start !== undefined && end !== undefined) ranges.push([start, end])
      return
    }
    for (const child of node.children ?? []) walk(child)
  }
  walk(fromMarkdown(markdown, { extensions: [gfm()], mdastExtensions: [gfmFromMarkdown()] }))
  return ranges
}

/** Whether `at` lies in one of `ranges`. */
export function inCode(ranges: Array<[number, number]>, at: number): boolean {
  return ranges.some(([start, end]) => at >= start && at < end)
}
