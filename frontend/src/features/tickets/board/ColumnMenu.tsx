import { ArrowDownWideNarrow, MoreHorizontal } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import type { Schemas } from '@/lib/api'
import { useResetOrder } from './queries'

/** For a column somebody ordered by hand: back to the order by urgency. It asks first, as
 *  the order is everyone's and does not come back. */
export function ColumnMenu({ spaceId, status }: { spaceId: string; status: Schemas['StatusRef'] }) {
  const { t } = useTranslation()
  const [asking, setAsking] = useState(false)
  const reset = useResetOrder(spaceId, status.id)
  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button
            size="icon-xs"
            variant="ghost"
            aria-label={t('tickets.board.columnMenu', { status: status.name })}
          >
            <MoreHorizontal aria-hidden />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end">
          <DropdownMenuItem onSelect={() => setAsking(true)}>
            <ArrowDownWideNarrow aria-hidden />
            {t('tickets.board.reset.action')}
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
      <ConfirmDialog
        open={asking}
        title={t('tickets.board.reset.title', { status: status.name })}
        text={t('tickets.board.reset.text')}
        confirmLabel={t('tickets.board.reset.confirm')}
        pending={reset.isPending}
        error={reset.error}
        onConfirm={() => reset.mutate(undefined, { onSuccess: () => setAsking(false) })}
        onOpenChange={(open) => {
          if (!open) reset.reset()
          setAsking(open)
        }}
      />
    </>
  )
}
