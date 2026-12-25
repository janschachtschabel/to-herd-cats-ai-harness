import { useEditorState, type Editor } from '@tiptap/react'
import { Table } from 'lucide-react'
import { useRef } from 'react'
import { useTranslation } from 'react-i18next'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { ToolButton } from '../ToolButton'
import { canEditTable, editTable, insertTable, type TableAction } from './tableCommands'

const GROUPS: TableAction[][] = [
  ['rowBefore', 'rowAfter', 'columnBefore', 'columnAfter'],
  ['deleteRow', 'deleteColumn', 'deleteTable'],
]

/** Outside a table: inserts one. In a table: a menu for its rows and columns. */
export function TableTool({ editor, disabled }: { editor: Editor; disabled: boolean }) {
  const { t } = useTranslation()
  const toText = useRef(false)
  const can = useEditorState({
    editor,
    selector: ({ editor: current }) => ({
      inTable: current.isActive('table'),
      deleteRow: canEditTable(current, 'deleteRow'),
      deleteColumn: canEditTable(current, 'deleteColumn'),
    }),
  })
  if (!can.inTable) {
    return (
      <ToolButton
        label={t('wiki.live.tools.table')}
        icon={Table}
        disabled={disabled}
        onClick={() => insertTable(editor)}
      />
    )
  }
  const refused = (action: TableAction) =>
    (action === 'deleteRow' || action === 'deleteColumn') && !can[action]
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <ToolButton
          label={t('wiki.live.tools.editTable')}
          icon={Table}
          pressed
          disabled={disabled}
        />
      </DropdownMenuTrigger>
      <DropdownMenuContent
        className="w-auto"
        onCloseAutoFocus={(event) => {
          if (!toText.current) return
          toText.current = false
          event.preventDefault() // after a change the person goes on writing
          editor.view.focus()
        }}
      >
        {GROUPS.map((actions, i) => (
          <div key={actions[0]}>
            {i > 0 && <DropdownMenuSeparator />}
            {actions.map((action) => (
              <DropdownMenuItem
                key={action}
                disabled={refused(action)}
                onSelect={() => {
                  toText.current = editTable(editor, action)
                }}
              >
                {t(`wiki.live.insert.table.${action}`)}
              </DropdownMenuItem>
            ))}
          </div>
        ))}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
