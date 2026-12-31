import { Link, useNavigate } from '@tanstack/react-router'
import { Lock } from 'lucide-react'
import { lazy, Suspense } from 'react'
import { useTranslation } from 'react-i18next'
import { useMe } from '@/features/auth/queries'
import { Breadcrumbs } from '@/features/shared/Breadcrumbs'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { useWiki } from '@/features/wiki/WikiContext'
import { ApiError } from '@/lib/api'
import { boardAbilities } from './abilities'
import { BoardMenu } from './BoardMenu'
import { LostWords } from './LostWords'
import { useBoard } from './queries'

// The canvas weighs more than the rest of the page: only who opens a board loads it.
const BoardCanvas = lazy(() => import('./canvas/BoardCanvas'))

const isGone = (error: unknown) => error instanceof ApiError && error.status === 404

/** One whiteboard (`/spaces/<id>/whiteboards/<board>`): the way back, its title and menu,
 *  and the board itself over the whole width. */
export function BoardScreen({ boardId }: { boardId: string }) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { space } = useWiki()
  const me = useMe()
  const abilities = boardAbilities(me, space.my_role)
  const board = useBoard(boardId)
  const params = { spaceId: space.id }
  if (board.isPending) return <LoadingState />
  // Deleted, or no longer hers to see, while it was open.
  if (board.isError && (!board.data || isGone(board.error)))
    return (
      <div className="flex flex-col gap-6">
        <ErrorState error={board.error} onRetry={() => void board.refetch()} />
        <LostWords boardId={boardId} />
      </div>
    )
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
      <Suspense fallback={<LoadingState />}>
        <BoardCanvas
          // Never what one person wrote in the hands of the next one signed in here.
          key={`${boardId}:${me?.user.id}`}
          boardId={boardId}
          title={title}
          canEdit={abilities.edit}
        />
      </Suspense>
    </section>
  )
}
