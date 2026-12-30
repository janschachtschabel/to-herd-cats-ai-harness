import { MoreHorizontal, Pencil, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { useMe } from '@/features/auth/queries'
import { errorMessage } from '@/lib/errors'
import { notify } from '@/lib/notify'
import { notifyWithUndo } from '@/lib/undo'
import type { BoardAbilities } from './abilities'
import { EditBoardDialog, type BoardRow } from './BoardDialog'
import { useBoardMutations, type Board } from './queries'

/** What one seldom does to a whiteboard: rename it (moderators also lock it for AI) and
 *  delete it, which can be taken back. Another person's is deleted by moderators. */
export function BoardMenu({
  board,
  abilities,
  onDeleted,
}: {
  board: BoardRow & Pick<Board, 'created_by'>
  abilities: BoardAbilities
  onDeleted?: () => void
}) {
  const { t } = useTranslation()
  const me = useMe()
  const [editing, setEditing] = useState(false)
  const { remove, restore } = useBoardMutations(board)
  if (!abilities.edit) return null
  const deletable = abilities.moderate || board.created_by.id === me?.user.id
  const id = `board:${board.id}`
  const title = board.title
  const deleteIt = () =>
    remove.mutate(board.version, {
      onSuccess: () => {
        notifyWithUndo(t, {
          id,
          text: t('boards.deleted', { title }),
          undone: t('boards.restored', { title }),
          undo: () => restore.mutateAsync(),
        })
        onDeleted?.()
      },
      onError: (error) => notify({ id, text: errorMessage(t, error), tone: 'error' }),
    })
  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button size="icon-sm" variant="ghost" aria-label={t('boards.more', { title })}>
            <MoreHorizontal aria-hidden />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end">
          <DropdownMenuItem onSelect={() => setEditing(true)}>
            <Pencil aria-hidden />
            {t(abilities.moderate ? 'boards.settings' : 'boards.rename')}
          </DropdownMenuItem>
          {deletable && (
            <DropdownMenuItem variant="destructive" disabled={remove.isPending} onSelect={deleteIt}>
              <Trash2 aria-hidden />
              {t('boards.delete')}
            </DropdownMenuItem>
          )}
        </DropdownMenuContent>
      </DropdownMenu>
      <EditBoardDialog
        board={board}
        mayLock={abilities.moderate}
        open={editing}
        onOpenChange={setEditing}
      />
    </>
  )
}
