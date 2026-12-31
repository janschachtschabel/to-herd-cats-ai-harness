import { useTranslation } from 'react-i18next'
import type { Conversation } from '@/lib/api'

/** In place of the composer where one may only read: why (`text`: the place knows better). */
export function CannotPost({ conversation, text }: { conversation: Conversation; text?: string }) {
  const { t } = useTranslation()
  return (
    <p className="border-t pt-3 text-sm text-muted-foreground" role="note">
      {text ??
        (conversation.archived_at
          ? t('messaging.composer.archived')
          : t('messaging.composer.readOnly'))}
    </p>
  )
}
