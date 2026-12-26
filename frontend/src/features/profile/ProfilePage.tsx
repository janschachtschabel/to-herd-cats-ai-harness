import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { Label } from '@/components/ui/label'
import { NativeSelect } from '@/components/ui/native-select'
import { ProfileSection } from '@/features/shared/ProfileSection'
import { PageHeader } from '@/features/shared/states'
import { MyUsage } from '@/features/ai/usage/MyUsage'
import { DriveAccounts } from '@/features/drive/accounts/DriveAccounts'
import { TokensLink } from '@/features/tokens/TokensLink'
import { SUPPORTED_LOCALES, type Locale } from '@/lib/i18n'
import { LinkedAccounts } from './identities/LinkedAccounts'
import { PasswordForm } from './PasswordForm'
import { Presentation } from './presentation/Presentation'
import { SessionsSection } from './sessions/SessionsSection'
import { TimeZoneSection } from './TimeZoneSection'
import { TotpSection } from './totp/TotpSection'
import { useChangeLocale } from './queries'
import { Mailboxes } from '@/features/mail/mailboxes/Mailboxes'

/** The person's own settings; `linked`/`linkError` come back from linking an account. */
export function ProfilePage({ linked, linkError }: { linked?: string; linkError?: string }) {
  const { t, i18n } = useTranslation()
  const changeLocale = useChangeLocale()
  const languageId = useId()
  return (
    <div>
      <PageHeader title={t('profile.title')} description={t('profile.description')} />
      <div className="section-columns">
        <Presentation />
        <ProfileSection title={t('profile.languageAndZone')}>
          <div className="flex flex-col gap-2">
            <Label htmlFor={languageId}>{t('profile.language')}</Label>
            <NativeSelect
              id={languageId}
              value={i18n.language}
              onChange={(event) => changeLocale(event.target.value as Locale)}
            >
              {SUPPORTED_LOCALES.map((locale) => (
                <option key={locale} value={locale}>
                  {t(`userMenu.locales.${locale}`)}
                </option>
              ))}
            </NativeSelect>
          </div>
          <TimeZoneSection />
        </ProfileSection>
        <ProfileSection title={t('profile.password.title')}>
          <PasswordForm />
        </ProfileSection>
        <TotpSection />
        <SessionsSection />
        <LinkedAccounts linked={linked} linkError={linkError} />
        <DriveAccounts />
        <Mailboxes />
        <TokensLink />
        <MyUsage />
      </div>
    </div>
  )
}
