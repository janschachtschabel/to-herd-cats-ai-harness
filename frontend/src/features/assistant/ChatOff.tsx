import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { EmptyState } from '@/features/shared/states'

/** No chat now: switched off, or no model assigned; whoever may change it gets the way
 *  there. As long as nobody ever chatted or saved (`noRow`) the chat is on, so the model is
 *  what is missing. */
export function ChatOff({ canSetUp, noRow }: { canSetUp: boolean; noRow: boolean }) {
  const { t } = useTranslation()
  if (canSetUp && noRow) {
    return (
      <EmptyState text={t('assistant.off.noModel')}>
        <Button asChild variant="outline">
          <Link to="/admin/ai/assignments">{t('assistant.admin.modelLink')}</Link>
        </Button>
      </EmptyState>
    )
  }
  return (
    <EmptyState text={t(canSetUp ? 'assistant.off.manager' : 'assistant.off.person')}>
      {canSetUp && (
        <Button asChild variant="outline">
          <Link to="/admin/assistant">{t('assistant.off.setUp')}</Link>
        </Button>
      )}
    </EmptyState>
  )
}
