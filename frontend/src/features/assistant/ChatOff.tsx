import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { EmptyState } from '@/features/shared/states'

/** No chat now: no model assigned, or switched off; whoever may change it gets the way
 *  there. */
export function ChatOff({ canSetUp, hasModel }: { canSetUp: boolean; hasModel: boolean }) {
  const { t } = useTranslation()
  if (!hasModel) {
    return (
      <EmptyState text={t(canSetUp ? 'assistant.off.noModel' : 'assistant.off.noModelPerson')}>
        {canSetUp && (
          <Button asChild variant="outline">
            <Link to="/admin/ai/assignments">{t('assistant.admin.modelLink')}</Link>
          </Button>
        )}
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
