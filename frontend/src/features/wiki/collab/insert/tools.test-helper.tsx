import { fireEvent } from '@testing-library/react'
import type { Editor } from '@tiptap/core'
import type { ReactNode } from 'react'
import type { TreeNode } from '@/lib/api'
import { makeSpace } from '@/test/api'
import { renderWithRouter } from '@/test/withRouter'
import { wikiAbilities } from '../../abilities'
import { pageNames } from '../../obsidian/names'
import { WikiContext } from '../../WikiContext'

/** The editor's tools in a wiki holding `nodes`. */
export function renderTools(children: ReactNode, nodes: TreeNode[] = []) {
  const space = makeSpace({ id: 'space-1', my_role: 'editor' })
  return renderWithRouter(
    <WikiContext.Provider
      value={{
        space,
        me: null,
        abilities: wikiAbilities(space, null),
        nodes,
        titles: pageNames(nodes),
        createPage: () => {},
        tagFilter: null,
        filterByTag: () => {},
        reviewFilter: false,
        filterByReview: () => {},
      }}
    >
      {children}
    </WikiContext.Provider>,
  )
}

/** jsdom's editor lives outside the page unless put there; focus needs it inside. */
export function mount(editor: Editor): Editor {
  document.body.append(editor.view.dom.parentElement ?? editor.view.dom)
  return editor
}

/** A file the test's `fetch` can send: Vitest's `Request` cannot read a File of the
 *  installed jsdom, a Blob of Node's own passes. */
export async function sendable(name: string, type: string): Promise<File> {
  const blob = await new Response('x', { headers: { 'Content-Type': type } }).blob()
  return Object.assign(blob, { name }) as File
}

/** Picks a file; user-event's own upload takes jsdom's Files only. */
export function choose(input: HTMLElement, file: File) {
  fireEvent.change(input, { target: { files: [file] } })
}
