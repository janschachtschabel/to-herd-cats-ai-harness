import { Link } from '@tanstack/react-router'
import { Lock } from 'lucide-react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { useWhen } from '@/features/shared/When'
import type { ListedBoard } from './queries'

/** One whiteboard in a list: its title leads to it wherever the card is pressed. */
export function BoardCard({
  board,
  space,
  children,
}: {
  board: ListedBoard
  /** Named only where a list mixes spaces. */
  space?: string
  /** What else can be done with it. */
  children?: ReactNode
}) {
  const { t } = useTranslation()
  const when = useWhen()
  return (
    <li className="relative flex items-start justify-between gap-2 rounded-lg border p-4 focus-within:bg-muted/50 hover:bg-muted/50">
      <div className="min-w-0">
        <Link
          to="/spaces/$spaceId/whiteboards/$boardId"
          params={{ spaceId: board.space_id, boardId: board.id }}
          className="font-medium break-words after:absolute after:inset-0"
        >
          {board.title}
        </Link>
        {space && <p className="truncate text-sm">{space}</p>}
        <p className="mt-1 text-sm text-muted-foreground">
          {t('boards.elements', { count: board.elements })}
          {' · '}
          {t('boards.changed', { when: when(board.updated_at) })}
        </p>
        {board.no_ai && (
          <p className="mt-1 flex items-center gap-1 text-xs text-muted-foreground">
            <Lock className="size-3" aria-hidden />
            {t('boards.locked')}
          </p>
        )}
      </div>
      {children && <div className="relative">{children}</div>}
    </li>
  )
}
