import { useNavigate } from '@tanstack/react-router'
import { Plus, StickyNote } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { useMe } from '@/features/auth/queries'
import { EmptyState, ErrorState, LoadingState, LoadMore } from '@/features/shared/states'
import { useWiki } from '@/features/wiki/WikiContext'
import { boardAbilities } from './abilities'
import { BoardCard } from './BoardCard'
import { NewBoardDialog } from './BoardDialog'
import { BoardMenu } from './BoardMenu'
import { useBoards } from './queries'

/** A space's whiteboards (`/spaces/<id>/whiteboards`) as cards, newest first. */
export function BoardList() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { space } = useWiki()
  const abilities = boardAbilities(useMe(), space.my_role)
  const boards = useBoards(space.id)
  const [creating, setCreating] = useState(false)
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
            <BoardCard key={board.id} board={board}>
              <BoardMenu board={board} abilities={abilities} />
            </BoardCard>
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
          spaces={[space]}
          open={creating}
          onOpenChange={setCreating}
          onMade={(board) =>
            void navigate({
              to: '/spaces/$spaceId/whiteboards/$boardId',
              params: { spaceId: space.id, boardId: board.id },
            })
          }
        />
      )}
    </section>
  )
}
