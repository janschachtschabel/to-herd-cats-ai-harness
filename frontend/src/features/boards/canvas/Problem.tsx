import { X } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { errorMessage } from '@/lib/errors'
import type { Snapshot } from './api'

/** Why something is not stored, or was not done, above the board. */
export function Problem({
  problem,
  said,
  onRetry,
  onDiscard,
  onClose,
}: {
  problem: Snapshot['problem']
  /** What the last thing she did led to, where the board alone does not show it. */
  said: string | null
  onRetry: () => void
  onDiscard: () => void
  onClose: () => void
}) {
  const { t } = useTranslation()
  if (!problem && !said) return null
  const stopped = problem && !problem.waiting
  return (
    <div
      role={stopped ? 'alert' : 'status'}
      className="flex flex-wrap items-center gap-x-3 gap-y-2 rounded-lg border bg-card px-3 py-2 text-sm"
    >
      <p className={stopped ? 'text-destructive' : undefined}>
        {!problem
          ? said
          : problem.waiting
            ? t('boards.canvas.problem.waiting')
            : t('boards.canvas.problem.stopped', { why: errorMessage(t, problem.error) })}
      </p>
      {problem ? (
        <Button size="sm" variant="outline" onClick={onRetry}>
          {t('actions.retry')}
        </Button>
      ) : (
        <Button size="icon-sm" variant="ghost" aria-label={t('actions.close')} onClick={onClose}>
          <X aria-hidden />
        </Button>
      )}
      {stopped && (
        <Button size="sm" variant="ghost" onClick={onDiscard}>
          {t('boards.canvas.problem.discard')}
        </Button>
      )}
    </div>
  )
}
