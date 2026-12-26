import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { HelpSwitch } from '@/features/shared/help/HelpSwitch'
import { WikiError } from '@/features/wiki/WikiError'
import type { WikiPage } from '@/lib/api'
import { useSetPageAiLock } from './lockQueries'

/** Locks a page for AI or lifts the lock, for the pages below it too if wanted. Locking
 *  proposes to take them along (what is sensitive rarely stops at one page), lifting
 *  does not. */
export function PageAiLockDialog({
  page,
  open,
  onOpenChange,
}: {
  page: WikiPage
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const lock = useSetPageAiLock(page)
  const [choice, setChoice] = useState<boolean | null>(null)
  const noAi = !page.no_ai
  const withChildren = choice ?? noAi
  const change = (on: boolean) => {
    if (!on) {
      setChoice(null)
      lock.reset()
    }
    onOpenChange(on)
  }
  return (
    <ConfirmDialog
      open={open}
      title={t(noAi ? 'ai.lock.confirmTitle' : 'ai.lock.unlockTitle')}
      text={t(noAi ? 'ai.lock.confirmText' : 'ai.lock.unlockText')}
      confirmLabel={t(noAi ? 'ai.lock.lockPage' : 'ai.lock.unlockPage')}
      pending={lock.isPending}
      error={lock.error}
      errorView={<WikiError error={lock.error} />}
      onOpenChange={change}
      onConfirm={() => lock.mutate({ noAi, withChildren }, { onSuccess: () => change(false) })}
    >
      <HelpSwitch
        checked={withChildren}
        onChange={setChoice}
        label={t('ai.lock.withChildren')}
        help={t(noAi ? 'ai.lock.withChildrenLock' : 'ai.lock.withChildrenUnlock')}
      />
    </ConfirmDialog>
  )
}
