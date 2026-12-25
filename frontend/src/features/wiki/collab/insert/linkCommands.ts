import type {} from '@tiptap/extension-link'
import type { Editor } from '@tiptap/react'
import { markInput } from '@collab/editor.mjs'
import { wikiLinks } from '@collab/wikilinks.mjs'
import type { TreeNode } from '@/lib/api'

const PAGE = '/go/page/'

/** The address of a page that keeps leading there when it is moved or renamed. */
export const pageAddress = (id: string) => `${PAGE}${id}`

/** The page a link leads to, or null for any other address. */
export const pageOfAddress = (href: string) =>
  href.startsWith(PAGE) ? href.slice(PAGE.length) : null

/** `[[Title]]`, which survives an export and is offered as missing once the page is
 *  gone; null where a title cannot be said that way (Markdown reads two spaces as one)
 *  or names several pages. */
export function wikiLink(page: TreeNode, nodes: readonly TreeNode[]): string | null {
  const title = page.title.trim()
  const same = nodes.filter((n) => n.title.trim().toLowerCase() === title.toLowerCase())
  const link = `[[${title}]]`
  const read = wikiLinks(link)
  if (/\s{2}|[^\S ]/.test(title)) return null
  return same.length === 1 && read.length === 1 && read[0]!.title === title ? link : null
}

/** The address of the link at the caret or in the selection. */
export function currentLink(editor: Editor): string | null {
  return editor.isActive('link') ? String(editor.getAttributes('link').href ?? '') : null
}

/** Whether there is something to link: not where a picture or a divider alone is
 *  selected (a picture takes no link, `schema.mjs`). */
export function canLink({ state }: Editor): boolean {
  const { empty, from, to } = state.selection
  return empty || state.doc.textBetween(from, to).trim() !== ''
}

/** Links the link at the caret anew, or the selected text, or inserts `label` as a link;
 *  what is typed next is no part of it. Pictures in between stay without: the shared
 *  text keeps no link on them. False once the text is read-only. */
export function setLink(editor: Editor, href: string, label: string): boolean {
  if (!editor.isEditable) return false
  markInput(editor)
  const chain = editor.chain().focus()
  if (editor.isActive('link')) chain.extendMarkRange('link').setLink({ href })
  else if (!editor.state.selection.empty) chain.setLink({ href })
  else {
    chain.insertContent({ type: 'text', text: label, marks: [{ type: 'link', attrs: { href } }] })
  }
  return chain
    .command(({ tr, commands }) => {
      const { from, to } = tr.selection
      const link = tr.doc.type.schema.marks.link!
      tr.doc.nodesBetween(from, to, (node, pos) => {
        if (node.isAtom && !node.isText && link.isInSet(node.marks)) tr.removeNodeMark(pos, link)
      })
      const done = commands.setTextSelection(to)
      tr.setStoredMarks([])
      return done
    })
    .run()
}

/** Inserts text at the caret (a wiki link). */
export function insertText(editor: Editor, value: string): boolean {
  if (!editor.isEditable) return false
  markInput(editor)
  return editor.chain().focus().insertContent({ type: 'text', text: value }).run()
}
