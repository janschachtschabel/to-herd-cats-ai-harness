import { useEditorState, type Editor } from '@tiptap/react'
import { Link } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { ToolButton } from '../ToolButton'
import { InsertDialog } from './InsertDialog'
import { LinkForm } from './LinkForm'

/** Links the selected text, inserts a link, or changes the one at the caret. */
export function LinkTool({ editor, disabled }: { editor: Editor; disabled: boolean }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const { inLink, inCode } = useEditorState({
    editor,
    selector: ({ editor: current }) => ({
      inLink: current.isActive('link'),
      inCode: current.isActive('codeBlock') || current.isActive('code'),
    }),
  })
  return (
    <>
      <ToolButton
        label={t('wiki.live.tools.link')}
        icon={Link}
        pressed={inLink}
        disabled={disabled || inCode}
        onClick={() => setOpen(true)}
      />
      <InsertDialog
        editor={editor}
        title={t(inLink ? 'wiki.live.insert.link.editTitle' : 'wiki.live.insert.link.title')}
        description={t('wiki.live.insert.link.description')}
        open={open}
        onOpenChange={setOpen}
      >
        {(done) => (
          <LinkForm
            editor={editor}
            readOnly={disabled}
            onDone={done}
            onCancel={() => setOpen(false)}
          />
        )}
      </InsertDialog>
    </>
  )
}
