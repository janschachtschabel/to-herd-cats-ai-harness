import { Link, useNavigate } from '@tanstack/react-router'
import { Lock } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useMe } from '@/features/auth/queries'
import { Breadcrumbs } from '@/features/shared/Breadcrumbs'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { useWiki } from '@/features/wiki/WikiContext'
import { ApiError } from '@/lib/api'
import { boardAbilities } from './abilities'
import { BoardMenu } from './BoardMenu'
import { useBoard } from './queries'

const isGone = (error: unknown) => error instanceof ApiError && error.status === 404

/** One whiteboard (`/spaces/<id>/whiteboards/<board>`): the way back, its title and menu,
 *  and the board itself over the whole width. */
export function BoardScreen({ boardId }: { boardId: string }) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { space } = useWiki()
  const abilities = boardAbilities(useMe(), space.my_role)
  const board = useBoard(boardId)
  const params = { spaceId: space.id }
  if (board.isPending) return <LoadingState />
  // Deleted, or no longer hers to see, while it was open.
  if (board.isError && (!board.data || isGone(board.error)))
    return <ErrorState error={board.error} onRetry={() => void board.refetch()} />
  const { title, no_ai } = board.data
  return (
    <section aria-label={title} className="flex flex-col gap-3">
      <div className="flex items-center justify-between gap-3">
        <div className="flex min-w-0 flex-wrap items-center gap-x-4 gap-y-1">
          <Breadcrumbs label={t('boards.path')} current={title}>
            <Link to="/spaces/$spaceId/whiteboards" params={params}>
              {t('boards.title')}
            </Link>
          </Breadcrumbs>
          {no_ai && (
            <span className="flex items-center gap-1 text-xs text-muted-foreground">
              <Lock className="size-3" aria-hidden />
              {t('boards.locked')}
            </span>
          )}
        </div>
        <BoardMenu
          board={board.data}
          abilities={abilities}
          onDeleted={() => void navigate({ to: '/spaces/$spaceId/whiteboards', params })}
        />
      </div>
    </section>
  )
}
