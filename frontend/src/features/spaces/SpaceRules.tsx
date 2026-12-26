import { BotOff } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import type { Space } from '@/lib/api'

/** What holds in this space for AI, agents and reviews, shown to every member (review row
 *  R4): it decides what agents read and write here. Changing it stays in the settings
 *  dialog, for those who manage the space. */
export function SpaceRules({ space }: { space: Space }) {
  const { t } = useTranslation()
  const locations = space.allowed_locations.map((l) => t(`ai.locations.${l}`)).join(', ')
  const ai =
    space.ai_policy === 'restricted'
      ? t('spaces.rules.restricted', { locations })
      : t(`ai.policy.values.${space.ai_policy}`)
  const review =
    space.review_interval_days === null
      ? t('spaces.rules.noReview')
      : t('spaces.rules.reviewDays', { count: space.review_interval_days })
  return (
    <div className="mb-4 text-sm text-muted-foreground">
      {space.ai_policy === 'none' && (
        <p className="mb-1 flex items-center gap-1.5 font-medium text-foreground">
          <BotOff className="size-4 shrink-0" aria-hidden />
          {t('ai.lock.spaceLocked')}
        </p>
      )}
      <p>
        {t('spaces.rules.line', {
          ai,
          write: t(`spaces.agentWrite.values.${space.agent_write_policy}`),
          review,
        })}
      </p>
    </div>
  )
}
