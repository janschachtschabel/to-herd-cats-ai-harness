import { useEditorState, type Editor } from '@tiptap/react'
import { Sigma } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { ToolButton } from '../ToolButton'
import { FormulaForm } from './FormulaForm'
import { canInsertFormula, selectedFormula } from './formulaCommands'
import { InsertDialog } from './InsertDialog'

/** Inserts a formula, or changes the selected one; a press on a formula in the text opens
 *  it too (`open` is the surface's). */
export function FormulaTool({
  editor,
  disabled,
  open,
  onOpenChange,
}: {
  editor: Editor
  disabled: boolean
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const { selected, refused } = useEditorState({
    editor,
    selector: ({ editor: current }) => ({
      selected: selectedFormula(current.state) !== null,
      refused: !canInsertFormula(current),
    }),
  })
  return (
    <>
      <ToolButton
        label={t('wiki.live.tools.formula')}
        icon={Sigma}
        pressed={selected}
        disabled={disabled || refused}
        onClick={() => onOpenChange(true)}
      />
      <InsertDialog
        editor={editor}
        title={t(
          selected ? 'wiki.live.insert.formula.editTitle' : 'wiki.live.insert.formula.title',
        )}
        description={t('wiki.live.insert.formula.description')}
        open={open}
        onOpenChange={onOpenChange}
      >
        {(done) => (
          <FormulaForm
            editor={editor}
            readOnly={disabled}
            onDone={done}
            onCancel={() => onOpenChange(false)}
          />
        )}
      </InsertDialog>
    </>
  )
}
