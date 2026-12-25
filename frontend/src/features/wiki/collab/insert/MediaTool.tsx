import { useEditorState, type Editor } from '@tiptap/react'
import { ImagePlus, Paperclip } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useUploadAttachment } from '../../attachments/queries'
import { ToolButton } from '../ToolButton'
import { InsertDialog } from './InsertDialog'
import { MediaForm, type MediaKind } from './MediaForm'

/** Inserts an image, or a link to a file: uploaded to the page, or one it has already. */
export function MediaTool({
  kind,
  editor,
  disabled,
  pageId,
}: {
  kind: MediaKind
  editor: Editor
  disabled: boolean
  pageId: string
}) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const upload = useUploadAttachment(pageId)
  const inCode = useEditorState({
    editor,
    selector: ({ editor: current }) => current.isActive('codeBlock'),
  })
  const change = (next: boolean) => {
    if (next) upload.reset()
    setOpen(next)
  }
  return (
    <>
      <ToolButton
        label={t(`wiki.live.tools.${kind}`)}
        icon={kind === 'image' ? ImagePlus : Paperclip}
        disabled={disabled || inCode}
        onClick={() => change(true)}
      />
      <InsertDialog
        editor={editor}
        title={t(`wiki.live.insert.${kind}.title`)}
        description={t(`wiki.live.insert.${kind}.description`)}
        open={open}
        busy={upload.isPending}
        onOpenChange={change}
      >
        {(done) => (
          <MediaForm
            kind={kind}
            editor={editor}
            readOnly={disabled}
            pageId={pageId}
            upload={upload}
            onDone={done}
            onCancel={() => change(false)}
          />
        )}
      </InsertDialog>
    </>
  )
}
