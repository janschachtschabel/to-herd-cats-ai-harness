import CollaborationCaret from '@tiptap/extension-collaboration-caret'
import { EditorContent, useEditor } from '@tiptap/react'
import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { useTranslation } from 'react-i18next'
import type * as Y from 'yjs'
import { FIELD, liveExtensions } from '@collab/editor.mjs'
import { coveredBy } from './barRoom'
import type { LiveConnection } from './connect'
import { DroppedFilesNote } from './insert/DroppedFilesNote'
import { FormulaTool } from './insert/FormulaTool'
import { FormulaView } from './insert/formulaView'
import { LinkTool } from './insert/LinkTool'
import { MediaTool } from './insert/MediaTool'
import { pastedHtml } from './insert/pastedHtml'
import type { Uploads } from './insert/uploads'
import { useDroppedFiles } from './insert/useDroppedFiles'
import { Toolbar } from './Toolbar'

/** The visual editor on the page's Y.Doc, with the collab process's own editor (so what
 *  is typed here is exactly what the server can write as Markdown, and the server knows
 *  what this editor does on loading) and the other people's cursors. */
export function LiveSurface({
  pageId,
  doc,
  connection,
  editable,
  label,
  userName,
  uploads,
  toolbarSlot,
  onContentError,
  onLoadMutation,
}: {
  pageId: string
  doc: Y.Doc
  connection: LiveConnection | null
  editable: boolean
  label: string
  userName: string
  /** The pasted and dropped files on their way into the text. */
  uploads: Uploads
  /** Where the toolbar goes: the bar that stays in sight (`EditorBar`). */
  toolbarSlot: HTMLElement | null
  /** The shared document holds what the schema does not allow (review M2 S1). */
  onContentError: () => void
  /** The editor changed the document it had just loaded before the person did anything
   *  (review M2 ruling B): the change was not applied, so nothing was sent. */
  onLoadMutation: () => void
}) {
  const provider = connection?.provider ?? null
  const files = useDroppedFiles(pageId, uploads)
  const { t } = useTranslation()
  // Read when the editor scrolls to its caret: the bar's height changes with its lines.
  const slot = useRef(toolbarSlot)
  useEffect(() => {
    slot.current = toolbarSlot
  })
  const [clear] = useState(() => ({
    get top() {
      return coveredBy(slot.current) || 5
    },
    right: 5,
    bottom: 5,
    left: 5,
  }))
  const hint = t('wiki.live.insert.formula.press')
  const [formulaOpen, setFormulaOpen] = useState(false)
  const editor = useEditor(
    {
      extensions: [
        ...liveExtensions({
          document: doc,
          field: FIELD,
          onLoadMutation: () => {
            // Not from inside the editor's transaction: stop right after it.
            queueMicrotask(onLoadMutation)
            return false
          },
        }),
        FormulaView.configure({ hint, onOpen: () => setFormulaOpen(true) }),
        ...(provider
          ? [CollaborationCaret.configure({ provider, user: { name: userName, color: '#64748b' } })]
          : []),
      ],
      editable,
      // Content the schema does not allow is never repaired into the shared document
      // (the repair would be saved): the session stops instead.
      enableContentCheck: true,
      onContentError: ({ disableCollaboration }) => {
        onContentError()
        disableCollaboration()
      },
      editorProps: {
        handlePaste: files.handlePaste,
        handleDrop: files.handleDrop,
<<<<<<< HEAD
        scrollThreshold: clear,
        scrollMargin: clear,
=======
        transformPastedHTML: pastedHtml,
>>>>>>> fix2
        attributes: {
          'aria-label': label,
          'aria-multiline': 'true',
          role: 'textbox',
          class: 'min-h-[24rem] px-4 py-3 outline-none',
        },
      },
    },
    [doc, provider],
  )
  const { attach } = files
  useEffect(() => attach(editor), [attach, editor])
  useEffect(() => {
    editor?.setEditable(editable)
  }, [editor, editable])
  if (!editor) return null
  return (
    <div className="wiki-editor rounded-lg border focus-within:ring-2 focus-within:ring-ring/50">
      {toolbarSlot &&
        createPortal(
          <Toolbar editor={editor} disabled={!editable}>
            <LinkTool editor={editor} disabled={!editable} />
            <FormulaTool
              editor={editor}
              disabled={!editable}
              open={formulaOpen}
              onOpenChange={setFormulaOpen}
            />
            <MediaTool kind="image" editor={editor} disabled={!editable} pageId={pageId} />
            <MediaTool kind="file" editor={editor} disabled={!editable} pageId={pageId} />
          </Toolbar>,
          toolbarSlot,
        )}
      <DroppedFilesNote files={files} />
      <EditorContent editor={editor} />
    </div>
  )
}
