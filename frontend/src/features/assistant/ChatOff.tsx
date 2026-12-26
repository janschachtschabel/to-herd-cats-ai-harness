import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { EmptyState } from '@/features/shared/states'

/** The chat is switched off; whoever may switch it on gets the way there. */
export function ChatOff({ canSetUp }: { canSetUp: boolean }) {
  const { t } = useTranslation()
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
