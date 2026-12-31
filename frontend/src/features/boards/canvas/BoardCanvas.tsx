import { ReactFlowProvider } from '@xyflow/react'
import { ErrorState, LoadingState } from '@/features/shared/states'
import '@xyflow/react/dist/base.css'
import '@/styles/board.css'
import { Surface } from './Surface'
import { useBoardItems } from './useBoardItems'

/** A board to work on: endless paper with notes, free text, frames and connections. */
export default function BoardCanvas({
  boardId,
  title,
  canEdit,
}: {
  boardId: string
  title: string
  canEdit: boolean
}) {
  const { sync, snapshot, read } = useBoardItems(boardId, title)
  if (!snapshot.loaded)
    return read.isError ? (
      <ErrorState error={read.error} onRetry={() => void read.refetch()} />
    ) : (
      <LoadingState />
    )
  return (
    <ReactFlowProvider>
      <Surface sync={sync} snapshot={snapshot} title={title} canEdit={canEdit} />
    </ReactFlowProvider>
  )
}
