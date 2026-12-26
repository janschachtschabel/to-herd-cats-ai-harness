import { Link } from '@tanstack/react-router'
import { KeyRound } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { hasPermission, useMe } from '@/features/auth/queries'
import { ProfileSection } from '@/features/shared/ProfileSection'

/** On the personal settings: where one's access tokens for AI clients are (only with
 *  `mcp.use`; everyone else sees nothing of the feature). */
export function TokensLink() {
  const { t } = useTranslation()
  const me = useMe()
  if (!hasPermission(me, 'mcp.use')) return null
  return (
    <ProfileSection title={t('tokens.profile.title')} description={t('tokens.profile.text')}>
      <div>
        <Button variant="outline" asChild>
          <Link to="/profile/tokens">
            <KeyRound aria-hidden />
            {t('tokens.profile.open')}
          </Link>
        </Button>
      </div>
    </ProfileSection>
  )
}
