import { Link, useNavigate } from '@tanstack/react-router'
import { Lock, Plus, StickyNote } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { useMe } from '@/features/auth/queries'
import { EmptyState, ErrorState, LoadingState, LoadMore } from '@/features/shared/states'
import { useWhen } from '@/features/shared/When'
import { useWiki } from '@/features/wiki/WikiContext'
import { boardAbilities } from './abilities'
import { NewBoardDialog } from './BoardDialog'
import { BoardMenu } from './BoardMenu'
import { useBoards } from './queries'

/** A space's whiteboards (`/spaces/<id>/whiteboards`) as cards, newest first. */
export function BoardList() {
  const { t } = useTranslation()
  const when = useWhen()
  const navigate = useNavigate()
  const { space } = useWiki()
  const abilities = boardAbilities(useMe(), space.my_role)
  const boards = useBoards(space.id)
  const [creating, setCreating] = useState(false)
  const params = { spaceId: space.id }
  return (
    <section aria-labelledby="boards-title" className="flex flex-col gap-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="min-w-0">
          <h2 id="boards-title" className="text-base font-semibold">
            {t('boards.title')}
          </h2>
          <p className="text-sm text-muted-foreground">{t('boards.description')}</p>
        </div>
        {abilities.edit && (
          <Button onClick={() => setCreating(true)}>
            <Plus aria-hidden />
            {t('boards.create')}
          </Button>
        )}
      </div>
      {boards.isPending ? (
        <LoadingState rows={3} />
      ) : boards.isError ? (
        <ErrorState error={boards.error} onRetry={() => void boards.refetch()} />
      ) : boards.items.length === 0 ? (
        <EmptyState
          icon={StickyNote}
          text={t(abilities.edit ? 'boards.empty' : 'boards.emptyReader')}
        />
      ) : (
        <ul className="card-grid gap-3">
          {boards.items.map((board) => (
            <li
              key={board.id}
              className="relative flex items-start justify-between gap-2 rounded-lg border p-4 focus-within:bg-muted/50 hover:bg-muted/50"
            >
              <div className="min-w-0">
                <Link
                  to="/spaces/$spaceId/whiteboards/$boardId"
                  params={{ ...params, boardId: board.id }}
                  className="font-medium break-words after:absolute after:inset-0"
                >
                  {board.title}
                </Link>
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
              <div className="relative">
                <BoardMenu board={board} abilities={abilities} />
              </div>
            </li>
          ))}
        </ul>
      )}
      <LoadMore
        hasMore={boards.hasMore}
        loading={boards.loadingMore}
        error={boards.moreError}
        onLoad={boards.loadMore}
      />
      {abilities.edit && (
        <NewBoardDialog
          spaceId={space.id}
          open={creating}
          onOpenChange={setCreating}
          onMade={(board) =>
            void navigate({
              to: '/spaces/$spaceId/whiteboards/$boardId',
              params: { ...params, boardId: board.id },
            })
          }
        />
      )}
    </section>
  )
}
