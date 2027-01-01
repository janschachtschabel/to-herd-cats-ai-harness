import { useNavigate } from '@tanstack/react-router'
import { Plus, StickyNote } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { useMe } from '@/features/auth/queries'
import {
  EmptyState,
  ErrorState,
  LoadingState,
  LoadMore,
  PageHeader,
} from '@/features/shared/states'
import { useSidebarSpaces } from '@/features/spaces/queries'
import { useSpaceName } from '@/features/spaces/useSpaceName'
import { boardAbilities } from './abilities'
import { BoardCard } from './BoardCard'
import { NewBoardDialog } from './BoardDialog'
import { useAllBoards } from './queries'

/** The whiteboards of all one's spaces (`/whiteboards`), the last changed first. Each
 *  belongs to its space and opens there. */
export function AllBoards() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const me = useMe()
  const nameOf = useSpaceName()
  const boards = useAllBoards()
  const spaces = useSidebarSpaces().items.filter((s) => boardAbilities(me, s.my_role).edit)
  const [creating, setCreating] = useState(false)
  const mayMake = spaces.length > 0
  return (
    <div>
      <PageHeader
        title={t('boards.title')}
        description={t('boards.allDescription')}
        actions={
          mayMake && (
            <Button onClick={() => setCreating(true)}>
              <Plus aria-hidden />
              {t('boards.create')}
            </Button>
          )
        }
      />
      {boards.isPending ? (
        <LoadingState rows={3} />
      ) : boards.isError ? (
        <ErrorState error={boards.error} onRetry={() => void boards.refetch()} />
      ) : boards.items.length === 0 ? (
        <EmptyState
          icon={StickyNote}
          text={t(mayMake ? 'boards.empty' : 'boards.allEmptyReader')}
        />
      ) : (
        <ul className="card-grid gap-3">
          {boards.items.map((board) => (
            <BoardCard
              key={board.id}
              board={board}
              space={nameOf({ id: board.space_id, name: board.space_name })}
            />
          ))}
        </ul>
      )}
      <LoadMore
        hasMore={boards.hasMore}
        loading={boards.loadingMore}
        error={boards.moreError}
        onLoad={boards.loadMore}
      />
      {mayMake && (
        <NewBoardDialog
          spaces={spaces}
          open={creating}
          onOpenChange={setCreating}
          onMade={(board) =>
            void navigate({
              to: '/spaces/$spaceId/whiteboards/$boardId',
              params: { spaceId: board.space_id, boardId: board.id },
            })
          }
        />
      )}
    </div>
  )
}
